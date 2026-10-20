from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..helper.data_helper import _cut_message
from ..helper.logging_config import logger
from ..helper.print import print as print
from ..messages import MSG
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
    preferred_username = C.PNP_SERVICE_USER
    if user:
        preferred_username = user.preferred_username

    factory = {
        C.PnpWork.DEFAULT_CONFIG: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_DEFAULT_CONFIG,
            preferred_username=preferred_username,
        ),
        C.PnpWork.NETBOX_CONFIG: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_NETBOX_CONFIG,
            preferred_username=preferred_username,
        ),
        C.PnpWork.IMAGE: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_IMAGE,
            preferred_username=preferred_username,
        ),
        C.PnpWork.RELOAD: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_RELOAD,
            preferred_username=preferred_username,
        ),
        C.PnpWork.DEVICEINFO: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_DEVICE_INFO,
            preferred_username=preferred_username,
        ),
        C.PnpWork.EXEC: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_EXECUTE,
            preferred_username=preferred_username,
        ),
        C.PnpWork.TOPOLOGY: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_TOPOLOGY,
            preferred_username=preferred_username,
        ),
        C.PnpWork.WRITE_MEM: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_WRITE_MEM,
            preferred_username=preferred_username,
        ),
        C.PnpWork.WRITE_ERASE: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_WRITE_ERASE,
            preferred_username=preferred_username,
        ),
        C.PnpWork.CERT_INSTALL: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_CERT_INSTALL,
            preferred_username=preferred_username,
        ),
        C.PnpWork.CERT_REMOVE: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_CERT_REMOVE,
            preferred_username=preferred_username,
        ),
        C.PnpWork.GET_RUNNING: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_GET_RUNNING,
            preferred_username=preferred_username,
        ),
        C.PnpWork.TOKEN_AUTH: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_TOKEN_AUTH,
            preferred_username=preferred_username,
        ),
        C.PnpWork.DEVICE_AUTH: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_DEVICE_AUTH,
            preferred_username=preferred_username,
        ),
        C.PnpWork.TERMINATE: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_TERMINATE,
            preferred_username=preferred_username,
        ),
        C.PnpWork.FILETRANSFER: D.DeviceLog(
            device_id=device_id,
            level="Info",
            message=MSG.DEVICE.LOG_FILETRANSFER,
            preferred_username=preferred_username,
        ),
    }

    return factory[work]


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
