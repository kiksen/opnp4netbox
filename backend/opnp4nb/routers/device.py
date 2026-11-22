from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..crud import base as B
from ..crud import device as dev
from ..crud import device_log as devlog
from ..crud import exec_result as execres
from ..crud import system_log as syslog
from ..dependencies import get_db, get_inventory_adapter
from ..helper.logging_config import logger
from ..helper.print import print as print
from ..messages import MSG
from ..models import database_models as D
from ..models import pydantic_models as P
from ..models import work_parameter_models as WP
from ..models.flow_models import FlowBulkRequest, FlowName, StackPrioPreview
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

    B.required_minimum_role(db, user, C.UserRoles.Admin, "get_all_devices")
    liste = await dev.get_all_devices(db)

    logger.debug(MSG.DEVICE.DEBUG_HALLO)

    return liste


@device.get(
    "/stats",
    summary="Get the device counts of all sites",
    description="You need to be admin. Counts all devices, the devices seen in the "
    "last minutes and the devices in the fast phase of the backoff.",
)
async def read_device_stats(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    minutes: Annotated[int, Query(ge=1, le=1440)] = 5,
) -> P.DeviceStats:

    B.required_minimum_role(db, user, C.UserRoles.Admin, "get_device_stats")
    return await dev.get_device_stats(db, minutes)


@device.delete("/bulk", status_code=200, summary="Delete several devices.")
async def delete_items(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    device_ids: list[int],
) -> list[P.Device]:
    """
    Delete several devices from database in one call!
    Admin can delete every device.
    For each device the user must have the Site assigned to their profile
    in order to be allowed to delete it.
    """

    devices: list[D.Device] = []
    for device_id in device_ids:
        device = await B.get_device(db, device_id, "bulk delete device by id")
        B.require_site(device.site, user)
        B.required_minimum_role(db, user, C.UserRoles.DefaultConfig)
        devices.append(device)

    await dev.delete_devices(db, devices)

    results: list[P.Device] = []
    for device in devices:
        await syslog.add_log(
            db,
            MSG.DEVICE.DELETED_BY_ID.format(
                username=user.preferred_username,
                hostname=device.hostname,
                serial_number=device.serial_number,
            ),
            preferred_username=user.preferred_username,
        )
        results.append(P.Device.model_validate(device))

    return results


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
    B.required_minimum_role(db, user, C.UserRoles.DefaultConfig)
    await dev.delete_device(db, device)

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


@device.patch("/bulk/flow", summary="Start a flow on several devices.")
async def put_devices_flow(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    request: FlowBulkRequest,
) -> list[P.DetailReturn]:
    """
    Start the same flow on several devices. Each device is checked for site
    access and started if it is not busy (see start_flow_by_user).
    """

    B.required_minimum_role(
        db, user, C.UserRoles.Reloader, "You need to be at least RELOADER!"
    )
    B.require_flow(request.flow, user)

    results: list[P.DetailReturn] = []
    for device_id in request.ids:
        device = await B.get_device(db, device_id)
        B.require_site(device.site, user)
        results.append(
            await dev.start_flow_by_user(
                db, device, user, request.flow, request.parameters
            )
        )

    return results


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
    "/{id}/exec-results",
    summary="Get last 10 exec results",
)
async def read_last_exec_results(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
    n: int = Query(default=10, ge=1, le=1000),
) -> list[P.ExecResult]:

    device = await B.get_device(db, id)

    B.require_site(device.site, user)

    return await execres.get_exec_results(db, device.id, n)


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

    B.required_minimum_role(db, user, C.UserRoles.Admin)

    return await dev.fix_lost_devices(db)


@device.patch("/{id}/flow/{flow}", summary="Start a flow on a device.")
async def put_device_flow(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
    flow: FlowName,
    parameters: list[WP.WorkParameters] | None = None,
) -> P.DetailReturn:
    """
    Start a flow on a device if it is not busy.
    The optional body holds parameters of single steps (identified by their `work`).
    """

    B.required_minimum_role(
        db, user, C.UserRoles.Reloader, "You need to be at least RELOADER!"
    )

    device = await B.get_device(db, id)
    B.require_site(device.site, user)
    B.require_flow(flow, user)

    return await dev.start_flow_by_user(db, device, user, flow, parameters)


@device.get(
    "/{id}/flow/STACK_PRIO/preview",
    summary="Preview of the flow STACK_PRIO",
    description="Current and target priority and the commands the flow would send. Based on the last device information.",
)
async def get_stack_prio_preview(
    db: Annotated[AsyncSession, Depends(get_db)],
    nb: Annotated[InventoryPort, Depends(get_inventory_adapter)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> StackPrioPreview:
    B.required_minimum_role(
        db, user, C.UserRoles.Reloader, "You need to be at least RELOADER!"
    )

    device = await B.get_device(db, id)
    B.require_site(device.site, user)
    B.require_flow(FlowName.STACK_PRIO, user)

    return await dev.preview_stack_prio(device, nb)


@device.delete("/{id}/flow", summary="Remove the flow of a device.")
async def delete_device_flow(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> P.DetailReturn:
    """Remove the flow and set the device back to idle (BYE)."""

    B.required_minimum_role(
        db, user, C.UserRoles.Reloader, "You need to be at least RELOADER!"
    )

    device = await B.get_device(db, id)
    B.require_site(device.site, user)

    return await dev.reset_flow_by_user(db, device, user)
