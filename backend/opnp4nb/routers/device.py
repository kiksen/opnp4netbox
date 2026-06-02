from typing import Annotated

from fastapi import APIRouter, Depends
from rich import print as print
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..config import config
from ..crud import base as B
from ..crud import device as dev
from ..crud import device_log as devlog
from ..crud import system_log as syslog
from ..dependencies import get_db, get_inventory_adapter
from ..helper.logging_config import logger
from ..messages import MSG
from ..models import database_models as D
from ..models import pydantic_models as P
from ..ports.inventory_port import InventoryPort

device = APIRouter(prefix="/device")


@device.get(
    "",
    summary="Get all devices",
    description="You need to be admin to get all devices",
)
async def read_item(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.Device]:

    B.require_role(db, user, C.UserRoles.Admin, "get_all_devices")
    liste = await dev.get_all_devices(db, user.oid)

    logger.debug(MSG.DEVICE.DEBUG_HALLO)

    return liste


@device.delete("/{id}", status_code=200, summary="Delete a specific device.")
async def delete_item(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> P.Device:
    """
    Delete a specific device from database!
    Admin can delete every device.
    The user must have the Site assigned to their profile in order to be allowed to delete the device.
    """

    device = await B.get_device(db, id, "delete device by id")
    B.require_site(device.site, user)
    B.require_role(
        db,
        user,
        [C.UserRoles.Admin, C.UserRoles.DefaultConfig, C.UserRoles.NetboxConfig],
    )
    await dev.delete_device(db, device)

    logger.info(
        MSG.DEVICE.DELETED_BY_ID.format(
            username=user.preferred_username,
            hostname=device.hostname,
            serial_number=device.serial_number,
        )
    )
    await syslog.add_log(
        db,
        MSG.DEVICE.DELETED_BY_ID.format(
            username=user.preferred_username,
            hostname=device.hostname,
            serial_number=device.serial_number,
        ),
        preferred_username=user.preferred_username,
    )
    result = P.Device.model_validate(device)

    return result


@device.patch("/{id}/work/{work}", summary="Assign new work to device.")
async def put_device_work(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    nb: Annotated[InventoryPort, Depends(get_inventory_adapter)],
    id: int,
    work: C.PnpWork,
) -> P.DetailReturn:
    """
    Assign new work to a device if the device work status is not working.
    """
    B.require_role(
        db,
        user,
        [C.UserRoles.Admin, C.UserRoles.NetboxConfig, C.UserRoles.DefaultConfig],
    )

    device = await B.get_device(db, id)
    B.require_site(device.site, user)

    work_obj = await B.get_work(db, work)
    B.require_work(work_obj, user)

    result = await dev.update_device_work_status_byUser(db, device, user, work)

    await devlog.add_log(db, devlog.log_set_work_factory(id, work, user))

    return result


@device.get(
    "/{id}/logs",
    summary="Get last 20 logs",
)
async def read_last_logs(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> list[P.DeviceLog]:

    device = await B.get_device(db, id)

    B.require_site(device.site, user)

    return await devlog.get_last_logs(db, device.id)


@device.get(
    "/{id}",
    summary="Get device by id",
)
async def read_device_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> P.Device:

    device = await B.get_device(db, id)

    B.require_site(device.site, user)

    return P.Device.model_validate(device)


@device.post(
    "/fixlost",
    summary="Fix lost devices",
    description="This call checks all devices for a valid connection to a site.",
)
async def fix_lost_devices(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> P.DetailReturn:

    B.require_role(
        db,
        user,
        [C.UserRoles.Admin],
    )

    return await dev.fix_lost_devices(db)


@device.get(
    "/devicetypes",
    summary="List all device types",
    description="This call checks all devices for a valid connection to a site.",
)
async def check_device_types(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    nb: Annotated[InventoryPort, Depends(get_inventory_adapter)],
) -> list[P.DeviceType]:

    B.require_role(
        db,
        user,
        [C.UserRoles.Admin],
    )

    device_types = await dev.get_all_model_types(db)
    ret_list = await nb.get_device_types(
        device_types, config.NETBOX.CF_FIRMWARE_FILENAME
    )

    return [P.DeviceType.model_validate(device_type) for device_type in ret_list]
