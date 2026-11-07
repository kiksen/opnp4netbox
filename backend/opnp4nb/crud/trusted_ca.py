from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import config
from ..exceptions import AlreadyExistsError, NotFoundError, WrongValueError
from ..helper.print import print as print
from ..helper.sudi import CaInfo, parse_ca_bundle
from ..messages import MSG
from ..models import database_models as D
from ..models import pydantic_models as P


async def get_all_trusted_cas(db: AsyncSession) -> list[P.TrustedCa]:
    result = await db.execute(select(D.TrustedCa).order_by(D.TrustedCa.name))
    return [P.TrustedCa.model_validate(ca) for ca in result.scalars().all()]


async def get_trusted_ca_db(db: AsyncSession, id: int) -> D.TrustedCa:
    result = await db.execute(select(D.TrustedCa).where(D.TrustedCa.id == id))
    trusted_ca = result.scalars().one_or_none()

    if not trusted_ca:
        raise NotFoundError(MSG.TRUSTED_CA.NOT_FOUND_BY_ID.format(id=id))

    return trusted_ca


async def get_ca_bundle(db: AsyncSession) -> bytes:
    """
    All trusted CAs as one PEM bundle. Empty bytes for an empty table -
    verify_device_auth then fails closed.
    """
    result = await db.execute(select(D.TrustedCa.pem).order_by(D.TrustedCa.id))
    return "".join(pem for pem in result.scalars().all()).encode()


def _check_ca(info: CaInfo) -> None:
    if not info.is_ca:
        raise WrongValueError(MSG.TRUSTED_CA.NOT_A_CA.format(subject=info.subject))
    if info.not_after <= datetime.now(timezone.utc):
        raise WrongValueError(MSG.TRUSTED_CA.EXPIRED.format(subject=info.subject))


async def _known_fingerprints(db: AsyncSession) -> set[str]:
    result = await db.execute(select(D.TrustedCa.fingerprint_sha256))
    return set(result.scalars().all())


async def add_trusted_cas(
    db: AsyncSession, new_ca: P.NewTrustedCa, verbose: bool = False
) -> list[D.TrustedCa]:
    """
    One PEM certificate or a whole bundle. Certificates that are already
    trusted are skipped, if nothing is left it is an error. A single bad
    certificate rejects the whole request.
    """
    infos = parse_ca_bundle(new_ca.pem.encode())
    if not infos:
        raise WrongValueError(MSG.TRUSTED_CA.NO_CERTIFICATE)

    for info in infos:
        _check_ca(info)

    known = await _known_fingerprints(db)
    created = []
    for info in infos:
        if info.fingerprint_sha256 in known:
            continue
        known.add(info.fingerprint_sha256)

        trusted_ca = D.TrustedCa(
            name=(new_ca.name if len(infos) == 1 and new_ca.name else info.cn),
            pem=info.pem,
            fingerprint_sha256=info.fingerprint_sha256,
            subject=info.subject,
            issuer=info.issuer,
            not_after=info.not_after,
        )
        db.add(trusted_ca)
        created.append(trusted_ca)

    if not created:
        raise AlreadyExistsError(MSG.TRUSTED_CA.ALREADY_EXISTS)

    await db.commit()
    for trusted_ca in created:
        await db.refresh(trusted_ca)
        if verbose:
            print(MSG.TRUSTED_CA.LOG_CREATED.format(name=trusted_ca.name))

    return created


async def delete_trusted_ca(
    db: AsyncSession, trusted_ca: D.TrustedCa, verbose: bool = False
) -> P.DetailReturn:
    # read before the delete, afterwards the object is expired
    result = trusted_ca.as_dict()

    await db.delete(trusted_ca)
    await db.commit()

    if verbose:
        print(MSG.TRUSTED_CA.DELETED.format(name=result["name"]))

    return P.return_message(
        MSG.TRUSTED_CA.DELETED.format(name=result["name"]), result=result
    )


async def _import_pem(db: AsyncSession, pem: bytes, source: str) -> None:
    """
    Seed import: unusable certificates are reported and skipped, they must not
    keep the application from starting. Every certificate is reported on the console.
    """
    known = await _known_fingerprints(db)
    added = False

    infos = parse_ca_bundle(pem)
    if not infos:
        print(f"trusted CA {source}: no certificate found")

    for info in infos:
        if info.fingerprint_sha256 in known:
            print(f"trusted CA {source}: '{info.cn}' already present")
            continue
        try:
            _check_ca(info)
        except WrongValueError as e:
            print(f"trusted CA {source}: skipped: {e}")
            continue
        known.add(info.fingerprint_sha256)
        db.add(
            D.TrustedCa(
                name=info.cn,
                pem=info.pem,
                fingerprint_sha256=info.fingerprint_sha256,
                subject=info.subject,
                issuer=info.issuer,
                not_after=info.not_after,
            )
        )
        print(f"trusted CA {source}: '{info.cn}' imported")
        added = True

    if added:
        await db.commit()


async def seed_trusted_cas(db: AsyncSession) -> None:
    """
    Import every *.pem in SUDI_CA_DIR at each start, already known certificates
    are skipped via their fingerprint.
    """
    directory = config.SUDI_CA_DIR
    if directory is None or not directory.is_dir():
        print(f"trusted CA directory {directory} not found, nothing imported")
        return

    for path in sorted(directory.glob("*.pem")):
        try:
            await _import_pem(db, path.read_bytes(), path.name)
        except OSError as e:
            print(f"trusted CA file {path} not readable: {e}")
