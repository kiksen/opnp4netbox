from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..crud import base as B
from ..crud import config_file as CF
from ..crud import system_log as system_log
from ..dependencies import get_db
from ..messages import MSG
from ..models import database_models as D
from ..models import pydantic_models as P

# The module variable is called config_file and not config, otherwise it would
# collide with the settings singleton in main.py (from .config import config).
# The url prefix and the table name stay "config".
config_file = APIRouter(prefix="/config")


@config_file.get("", response_model=list[P.ConfigFile])
async def read_all_configs(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.ConfigFile]:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Reloader,
        detailed_message="read all configs",
    )

    return await CF.get_all_configs(db)


@config_file.post("")
async def create_config(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    new_config: P.NewConfigFile,
) -> P.ConfigFile:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.DefaultConfig,
        detailed_message="create a config",
        verbose=False,
    )

    db_config = await CF.create_config(db, new_config)

    await system_log.add_user_log(
        db,
        user,
        MSG.CONFIG.LOG_CREATED.format(name=db_config.name),
        data=db_config.as_dict(),
    )

    return P.ConfigFile.model_validate(db_config)


@config_file.get("/{id}")
async def read_config(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> P.ConfigFile:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Reloader,
        detailed_message=f"read config {id}",
    )

    return await CF.get_config(db, id)


@config_file.put("/{id}")
async def update_config(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
    update: P.UpdateConfigFile,
) -> P.ConfigFile:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.DefaultConfig,
        detailed_message=f"update config {id}",
        verbose=False,
    )

    db_config = await CF.get_config_db(db, id)

    # remember the default state before the update, so the log says what the
    # change actually was (the star toggle in the UI is a plain update)
    was_default = db_config.is_default
    previous_default = await CF.get_default_config_db(db)
    previous_default_name = previous_default.name if previous_default else None

    db_config = await CF.update_config(db, db_config, update)

    if db_config.is_default and not was_default:
        if previous_default_name:
            message = MSG.CONFIG.LOG_SET_DEFAULT_REPLACING.format(
                name=db_config.name, previous=previous_default_name
            )
        else:
            message = MSG.CONFIG.LOG_SET_DEFAULT.format(name=db_config.name)
    elif was_default and not db_config.is_default:
        message = MSG.CONFIG.LOG_UNSET_DEFAULT.format(name=db_config.name)
    else:
        message = MSG.CONFIG.LOG_UPDATED.format(name=db_config.name)

    await system_log.add_user_log(db, user, message, data=db_config.as_dict())

    return P.ConfigFile.model_validate(db_config)


@config_file.delete("/{id}")
async def remove_config(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> P.DetailReturn:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.DefaultConfig,
        detailed_message=f"delete config {id}",
        verbose=False,
    )

    db_config = await CF.get_config_db(db, id)
    config_name = db_config.name

    result = await CF.delete_config(db, db_config)

    await system_log.add_user_log(
        db,
        user,
        MSG.CONFIG.LOG_DELETED.format(name=config_name),
        data=result.detail.result,
    )

    return result
