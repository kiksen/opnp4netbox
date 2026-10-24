from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..helper.data_helper import _cut_message
from ..helper.logging_config import logger
from ..helper.print import print as print
from ..models import database_models as D
from ..models import pydantic_models as P


async def add_log(
    db: AsyncSession, log: D.DeviceLog, level: Literal["info", "warn", "debug"] = "info"
) -> None:
    db.add(log)
    await db.commit()
    await db.refresh(log)

    if level == "warn":
        logger.warning(log)
    elif level == "debug":
        logger.debug(log)
    else:
        logger.info(log)


async def add_log_device_id(
    db: AsyncSession,
    device_id: int,
    message: str,
    preferred_username: str | None = None,
    level: Literal["info", "warn", "debug"] = "info",
) -> None:
    """
    Is ab bit faster to log
    """

    log = D.DeviceLog(
        device_id=device_id,
        level=level,
        message=_cut_message(message),
        preferred_username=preferred_username or "",
    )

    await add_log(db, log, level)


async def get_last_logs(
    db: AsyncSession, device_id: int, limit: int = 20
) -> list[P.DeviceLog]:
    query = (
        select(D.DeviceLog)
        .where(D.DeviceLog.device_id == device_id)
        .order_by(D.DeviceLog.timestamp.desc(), D.DeviceLog.id.desc())
        .limit(limit)
    )
    result = await db.execute(query)
    log_list = result.scalars().all()

    return [P.DeviceLog.model_validate(log_entry) for log_entry in log_list]
