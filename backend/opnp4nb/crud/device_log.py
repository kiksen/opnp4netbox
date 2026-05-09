from rich import print as print
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..helper.logging_config import logger
from ..models import database_models as D
from ..models import pydantic_models as P


def log_set_work_factory(
    device_id: int, work: C.PnpWork, user: D.User | None = None
) -> D.DeviceLog:
    """
    log_set_work_factory creates a DeviceLog object which is logged when a new work is set in the database.

    device_id
    work -> which work is prepared for the device
    """
    preferred_username = "pnp-service"
    if user:
        preferred_username = user.preferred_username

    factory = {
        C.PnpWork.DEFAULT_CONFIG: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message="Device can now pick up default config!",
            preferred_username=preferred_username,
        ),
        C.PnpWork.NETBOX_CONFIG: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message="Device can pick up netbox rendered config",
            preferred_username=preferred_username,
        ),
        C.PnpWork.IMAGE: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message="Device can donwload image!",
            preferred_username="pnp-service",
        ),
        C.PnpWork.RELOAD: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message="Device can pick up reload job!",
            preferred_username=preferred_username,
        ),
        C.PnpWork.DEVICEINFO: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message="Device can pick up device-info job!",
            preferred_username=preferred_username,
        ),
        C.PnpWork.EXEC: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message="Device can pick up execute command job!",
            preferred_username=preferred_username,
        ),
        C.PnpWork.TOPOLOGY: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message="Device can pick up topology job!",
            preferred_username=preferred_username,
        ),
    }

    return factory[work]


async def add_log(db: AsyncSession, log: D.DeviceLog) -> None:
    db.add(log)
    await db.commit()
    await db.refresh(log)
    logger.info(log)


async def add_log_device_id(
    db: AsyncSession,
    device_id: int,
    message: str,
    preferred_username: str | None = None,
    level: str = "Info",
) -> None:
    """
    Is ab bit faster to log
    """

    log = D.DeviceLog(
        device_id=device_id,
        level=level,
        message=message,
        preferred_username=preferred_username or "",
    )

    await add_log(db, log)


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
