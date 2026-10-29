from datetime import datetime, timedelta, timezone

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from httpx import AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from opnp4nb.config import config
from opnp4nb.crud import trusted_ca as TC
from opnp4nb.exceptions import AlreadyExistsError, WrongValueError
from opnp4nb.helper.sudi import parse_ca_bundle
from opnp4nb.models import database_models as D
from opnp4nb.models import pydantic_models as P

pytestmark = pytest.mark.asyncio(loop_scope="session")

API = "/api/v1/trusted-cas"


def _pem(cn: str, ca: bool = True, days: int = 365) -> str:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=30))
        .not_valid_after(now + timedelta(days=days))
        .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    return cert.public_bytes(serialization.Encoding.PEM).decode()


@pytest.fixture(autouse=True)
async def empty_table(db_session: AsyncSession):
    await db_session.execute(delete(D.TrustedCa))
    await db_session.commit()
    yield
    await db_session.execute(delete(D.TrustedCa))
    await db_session.commit()


def test_parse_bundle():
    infos = parse_ca_bundle((_pem("A") + _pem("B", ca=False)).encode())
    assert [i.cn for i in infos] == ["A", "B"]
    assert [i.is_ca for i in infos] == [True, False]
    assert parse_ca_bundle(b"garbage") == []


async def test_add_bundle_and_duplicates(db_session: AsyncSession):
    a, b = _pem("A"), _pem("B")
    created = await TC.add_trusted_cas(db_session, P.NewTrustedCa(pem=a + b))
    assert [c.name for c in created] == ["A", "B"]

    created = await TC.add_trusted_cas(db_session, P.NewTrustedCa(pem=a + _pem("C")))
    assert [c.name for c in created] == ["C"]

    with pytest.raises(AlreadyExistsError):
        await TC.add_trusted_cas(db_session, P.NewTrustedCa(pem=a))

    assert (await TC.get_ca_bundle(db_session)).count(b"BEGIN CERTIFICATE") == 3


async def test_add_rejects(db_session: AsyncSession):
    for pem in ("nope", _pem("leaf", ca=False), _pem("old", days=-1)):
        with pytest.raises(WrongValueError):
            await TC.add_trusted_cas(db_session, P.NewTrustedCa(pem=pem))


async def test_single_cert_name(db_session: AsyncSession):
    created = await TC.add_trusted_cas(
        db_session, P.NewTrustedCa(pem=_pem("A"), name="mein Name")
    )
    assert created[0].name == "mein Name"


async def test_empty_bundle(db_session: AsyncSession):
    assert await TC.get_ca_bundle(db_session) == b""


async def test_seed(db_session: AsyncSession, tmp_path, monkeypatch):
    seed = tmp_path / "seed.pem"
    seed.write_text(_pem("Seed"))
    cadir = tmp_path / "cas"
    cadir.mkdir()
    (cadir / "x.pem").write_text(_pem("Dir"))
    monkeypatch.setattr(config, "SUDI_CA_PEM_FILE", seed)
    monkeypatch.setattr(config, "SUDI_CA_DIR", cadir)

    await TC.seed_trusted_cas(db_session)
    await TC.seed_trusted_cas(db_session)  # idempotent
    names = sorted(c.name for c in await TC.get_all_trusted_cas(db_session))
    assert names == ["Dir", "Seed"]

    # befüllte Tabelle: Seed-Datei wird nicht erneut importiert
    await db_session.execute(delete(D.TrustedCa).where(D.TrustedCa.name == "Seed"))
    await db_session.commit()
    await TC.seed_trusted_cas(db_session)
    names = [c.name for c in await TC.get_all_trusted_cas(db_session)]
    assert names == ["Dir"]


async def test_api(client: AsyncClient):
    response = await client.post(API, json={"pem": _pem("A") + _pem("B")})
    assert response.status_code == 200, response.text
    assert len(response.json()) == 2

    response = await client.get(API)
    assert [c["name"] for c in response.json()] == ["A", "B"]

    id_ = response.json()[0]["id"]
    assert (await client.delete(f"{API}/{id_}")).status_code == 200
    assert (await client.delete(f"{API}/{id_}")).status_code == 404
    assert (await client.post(API, json={"pem": "nope"})).status_code == 400
