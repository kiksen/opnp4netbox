from typing import Annotated

from fastapi import APIRouter, Depends
from rich import print as print
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..crud import base as B
from ..crud import device as dev
from ..crud import device_log as devlog
from ..crud import system_log as syslog
from ..dependencies import get_db
from ..helper.logging_config import logger
from ..messages import MSG
from ..models import database_models as D
from ..models import pydantic_models as P

device = APIRouter(prefix="/device")


# Get All devices (when you are admin)
@device.get(
    "/",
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


# request: Request,
@device.get(
    "/{site_slug}",
    summary="Get all devices for a given site",
    description="Admin will get all devices, a user will get only devices if he as the site assigned. Otherweise a permission denied exception is raised.",
)
async def read_items_slug(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    site_slug: str,
) -> list[P.Device]:
    # print("--->", site_slug, "   ", user.site_list())
    B.require_site_slug(site_slug, user)

    liste = await dev.get_devices_for_siteSlug(db, site_slug)
    return liste


@device.delete("/id/{id}", status_code=200, summary="Delete a specific device.")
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


@device.put("/id/{device_id}/work/{work}", summary="Assign new work to device.")
async def put_device_work(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    device_id: int,
    work: C.PnpWork,
) -> P.DetailReturn:
    """
    Assign new work to a deivce if the device work status is not working.
    """
    B.require_role(
        db,
        user,
        [C.UserRoles.Admin, C.UserRoles.NetboxConfig, C.UserRoles.DefaultConfig],
    )

    # Check if user has access to device
    device = await B.get_device(db, device_id)
    B.require_site(device.site, user)

    # check if user has access to related work object
    work_obj = await B.get_work(db, work)
    B.require_work(work_obj, user)

    result = await dev.update_device_work_status_byUser(db, device, user, work)

    # log next work. use factory to create log object
    await devlog.add_log(db, devlog.log_set_work_factory(device_id, work, user))

    return result


@device.get(
    "/id/{id}/logs",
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
    "/id/{id}",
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


@device.put(
    "/fixlost",
    summary="Fix lost devices",
    description="This call  check all devices for a valid connection to a site.",
)
async def put_fix_lost_devices(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> P.DetailReturn:
    """
    Assign new work to a deivce if the device work status is not working.
    """
    B.require_role(
        db,
        user,
        [C.UserRoles.Admin],
    )

    return await dev.fix_lost_devices(db)
