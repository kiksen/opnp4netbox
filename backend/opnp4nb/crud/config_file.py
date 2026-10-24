import re

from sqlalchemy import select
from sqlalchemy import update as sa_update
from sqlalchemy.ext.asyncio import AsyncSession

from ..exceptions import AlreadyExistsError, NotFoundError, WrongValueError
from ..helper.print import print as print
from ..messages import MSG
from ..models import database_models as D
from ..models import pydantic_models as P

# Hard ceiling, far below MySQL MEDIUMTEXT (16MB) but well above any sane
# running-config. Better a 400 than a silently truncated config.
MAX_CONFIG_CHARS = 1_000_000


def _normalize(content: str) -> str:
    """
    CRLF/CR -> LF. Without this a config pasted from windows comes back from
    the server different from what was sent and the editor stays 'dirty'
    forever after a save.
    """
    return content.replace("\r\n", "\n").replace("\r", "\n")


def insert_default_interfaces(content: str) -> str:
    """
    Inserts a new "default interface X" line immediately above every
    existing "interface X" line, which is left untouched. Resets that
    interface to its factory state before the following interface config
    is applied on top of it.
    """
    return re.sub(
        r"^(interface\s+\S.*)$", r"default \1\n\1", content, flags=re.MULTILINE
    )


def _check_size(content: str) -> None:
    if len(content) > MAX_CONFIG_CHARS:
        raise WrongValueError(
            MSG.CONFIG.TOO_LARGE.format(size=len(content), max=MAX_CONFIG_CHARS)
        )


async def get_all_configs(
    db: AsyncSession, verbose: bool = False
) -> list[P.ConfigFile]:
    """
    All config files, sorted by name.
    """

    query = select(D.ConfigFile).order_by(D.ConfigFile.name)
    result = await db.execute(query)
    all_configs = result.scalars().all()

    config_list = [P.ConfigFile.model_validate(config) for config in all_configs]

    if verbose:
        print(config_list)

    return config_list


async def get_config_db(db: AsyncSession, id: int) -> D.ConfigFile:
    """
    Returns the ORM object, the router needs it for update and delete.
    """

    query = select(D.ConfigFile).where(D.ConfigFile.id == id)
    result = await db.execute(query)
    config_file = result.scalars().one_or_none()

    if not config_file:
        raise NotFoundError(MSG.CONFIG.NOT_FOUND_BY_ID.format(id=id))

    return config_file


async def get_config(db: AsyncSession, id: int) -> P.ConfigFile:
    return P.ConfigFile.model_validate(await get_config_db(db, id))


async def get_default_config_db(db: AsyncSession) -> D.ConfigFile | None:
    """
    The config used by the zero-touch auto-provisioning path, if one was
    marked as default. None if no config is marked.
    """

    query = select(D.ConfigFile).where(D.ConfigFile.is_default.is_(True))
    result = await db.execute(query)

    return result.scalars().first()


async def exists_config_name(
    db: AsyncSession, name: str, exclude_id: int | None = None
) -> D.ConfigFile | None:
    """
    Name uniqueness check. exclude_id lets an update keep its own name.
    Compared lower case, otherwise mysql (case insensitive by default) and
    sqlite (case sensitive) would disagree.
    """

    query = select(D.ConfigFile).where(D.ConfigFile.name.ilike(name))

    if exclude_id is not None:
        query = query.where(D.ConfigFile.id != exclude_id)

    result = await db.execute(query)

    return result.scalars().first()


async def create_config(
    db: AsyncSession, new_config: P.NewConfigFile, verbose: bool = False
) -> D.ConfigFile:
    if await exists_config_name(db, new_config.name):
        raise AlreadyExistsError(MSG.CONFIG.ALREADY_EXISTS.format(name=new_config.name))

    _check_size(new_config.content)

    config_file = D.ConfigFile(
        name=new_config.name,
        description=new_config.description,
        content=_normalize(new_config.content),
    )

    db.add(config_file)
    await db.commit()
    await db.refresh(config_file)

    if verbose:
        print(MSG.CONFIG.CREATED.format(name=config_file.name))

    return config_file


async def update_config(
    db: AsyncSession,
    config_file: D.ConfigFile,
    update: P.UpdateConfigFile,
    verbose: bool = False,
) -> D.ConfigFile:
    if await exists_config_name(db, update.name, exclude_id=config_file.id):
        raise AlreadyExistsError(MSG.CONFIG.ALREADY_EXISTS.format(name=update.name))

    _check_size(update.content)

    if update.is_default and not config_file.is_default:
        # Only one config may be the default at a time - clear the others.
        await db.execute(
            sa_update(D.ConfigFile)
            .where(D.ConfigFile.id != config_file.id)
            .values(is_default=False)
        )

    config_file.name = update.name
    config_file.description = update.description
    config_file.content = _normalize(update.content)
    config_file.is_default = update.is_default

    await db.commit()
    await db.refresh(config_file)

    if verbose:
        print(MSG.CONFIG.UPDATED.format(name=config_file.name))

    return config_file


async def delete_config(
    db: AsyncSession, config_file: D.ConfigFile, verbose: bool = False
) -> P.DetailReturn:
    # read before the delete, afterwards the object is expired
    result = config_file.as_dict()

    await db.delete(config_file)
    await db.commit()

    if verbose:
        print(MSG.CONFIG.DELETED.format(name=result["name"]))

    return P.return_message(
        MSG.CONFIG.DELETED.format(name=result["name"]), result=result
    )
