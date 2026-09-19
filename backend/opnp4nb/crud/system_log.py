from typing import Any, Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..helper.data_helper import _cut_message
from ..helper.logging_config import logger
from ..helper.print import print as print
from ..models import database_models as D
from ..models import pydantic_models as P


async def add_log(
    db: AsyncSession,
    message: str,
    data: dict[Any, Any] | None = None,
    preferred_username: str = "system",
    level: Literal["info", "warn", "debug"] = "info",
) -> D.SystemLog:
    """
    Docstring for add_user_log - will be called if a user is deleted or changed

    :param db: Description
    :param message: Description
    :type message: str
    :param data: Description
    :type data: dict
    """
    if data is None:
        data = {}

    log = D.SystemLog(
        preferred_username=preferred_username,
        message=_cut_message(message),
        data=data,
    )

    db.add(log)
    await db.commit()

    if level == "warn":
        logger.warning(log)
    elif level == "debug":
        logger.debug(log)
    else:
        logger.info(log)

    return log


async def add_user_log(
    db: AsyncSession,
    user: D.User,
    message: str,
    data: dict[str, Any] | None = None,
    level: Literal["info", "warn", "debug"] = "info",
) -> D.SystemLog:
    """
    Docstring for add_user_log - will be called if a user is deleted or changed

    :param db: Description
    :param user: Description
    :type user: D.User
    :param message: Description
    :type message: str
    :param data: Description
    :type data: dict
    """
    if data is None:
        data = {}

    log = D.SystemLog(
        preferred_username=user.preferred_username,
        message=_cut_message(message),
        data=data,
    )

    db.add(log)
    await db.commit()

    if level == "warn":
        logger.warning(log)
    elif level == "debug":
        logger.debug(log)
    else:
        logger.info(log)

    return log


async def get_system_logs(db: AsyncSession, limit: int = 20) -> list[P.SystemLog]:
    query = (
        select(D.SystemLog)
        .order_by(D.SystemLog.timestamp.desc(), D.SystemLog.id.desc())
        .limit(limit)
    )
    result = await db.execute(query)
    log_list = result.scalars().all()

    return [P.SystemLog.model_validate(log_entry) for log_entry in log_list]
