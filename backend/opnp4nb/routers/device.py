from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..crud import base as B
from ..crud import device as dev
from ..crud import device_log as devlog
from ..crud import exec_result as execres
from ..crud import flow as F
from ..crud import system_log as syslog
from ..dependencies import get_db, get_inventory_adapter
from ..exceptions import NotFoundError
from ..helper.logging_config import logger
from ..helper.print import print as print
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

    B.required_minimum_role(db, user, C.UserRoles.Admin, "get_all_devices")
    liste = await dev.get_all_devices(db)

    logger.debug(MSG.DEVICE.DEBUG_HALLO)

    return liste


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


@device.patch("/bulk", summary="Update work on several devices")
async def patch_devices(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    nb: Annotated[InventoryPort, Depends(get_inventory_adapter)],
    work_types: list[P.WorkType],
) -> list[P.DetailReturn]:
    """
    Assign new work (with parameters) to several devices in one call.
    Each WorkType carries its own device id and parameters.
    parameters=None resets the device back to idle (BYE).
    """

    B.required_minimum_role(
        db, user, C.UserRoles.Reloader, "You need to be at least RELOADER!"
    )

    results: list[P.DetailReturn] = []
    for work_type in work_types:
        device = await B.get_device(db, work_type.id)
        B.require_site(device.site, user)

        if work_type.parameters is not None:
            work_obj = await B.get_work(db, work_type.parameters.work)
            B.require_work(work_obj, user)

        result = await dev.set_device_work(db, device, user, work_type.parameters)

        if work_type.parameters is not None:
            await devlog.add_log(
                db,
                devlog.log_set_work_factory(
                    work_type.id, work_type.parameters.work, user
                ),
            )

        results.append(result)

    return results


@device.post("/bulk/flow", summary="Start a flow on several devices")
async def start_flow_bulk(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    flow_start: P.BulkFlowStart,
) -> list[P.FlowRun]:
    """
    Starts the same flow template (and inputs) on every device. All permissions are
    checked before the first flow is started.
    """
    B.required_minimum_role(
        db, user, C.UserRoles.Reloader, "You need to be at least RELOADER!"
    )

    template = await F.get_template_db(db, flow_start.template_id)
    await F.require_works(db, user, F.step_works(template.steps))

    devices: list[D.Device] = []
    for device_id in flow_start.device_ids:
        device = await B.get_device(db, device_id)
        B.require_site(device.site, user)
        devices.append(device)

    runs: list[P.FlowRun] = []
    for device in devices:
        run = await F.start_template(
            db, device, template, user.preferred_username, flow_start.inputs
        )
        runs.append(P.FlowRun.model_validate(run))

    return runs


@device.patch("/{id}", summary="Update device work")
async def patch_device(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    nb: Annotated[InventoryPort, Depends(get_inventory_adapter)],
    id: int,
    work_type: P.WorkType,
) -> P.DetailReturn:
    """
    Assign new work (with parameters) to a device via the WorkType discriminator payload.
    parameters=None resets the device back to idle (BYE).
    """

    # to set work the user needs to have at least one role assigned
    B.required_minimum_role(
        db, user, C.UserRoles.Reloader, "You need to be at least RELOADER!"
    )

    device = await B.get_device(db, id)
    B.require_site(device.site, user)

    if work_type.parameters is not None:
        work_obj = await B.get_work(db, work_type.parameters.work)
        B.require_work(work_obj, user)

    result = await dev.set_device_work(db, device, user, work_type.parameters)

    if work_type.parameters is not None:
        await devlog.add_log(
            db, devlog.log_set_work_factory(id, work_type.parameters.work, user)
        )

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

    # to set work the user needs to have at least one role assigned
    B.required_minimum_role(
        db, user, C.UserRoles.Reloader, "You need to be at least RELOADER!"
    )

    device = await B.get_device(db, id)
    B.require_site(device.site, user)

    work_obj = await B.get_work(db, work)
    B.require_work(work_obj, user)

    result = await dev.update_device_work_status_byUser(db, device, user, work)

    await devlog.add_log(db, devlog.log_set_work_factory(id, work, user))

    return result


@device.post("/{id}/flow", summary="Start a flow on a device")
async def start_flow(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
    flow_start: P.FlowStart,
) -> P.FlowRun:
    """
    Starts a flow template. The user needs the permission for every work of the flow.
    A waiting SINGLE work is replaced, any other running flow has to be aborted first.
    """
    B.required_minimum_role(
        db, user, C.UserRoles.Reloader, "You need to be at least RELOADER!"
    )

    device = await B.get_device(db, id)
    B.require_site(device.site, user)

    template = await F.get_template_db(db, flow_start.template_id)
    await F.require_works(db, user, F.step_works(template.steps))

    run = await F.start_template(
        db, device, template, user.preferred_username, flow_start.inputs
    )
    return P.FlowRun.model_validate(run)


@device.delete("/{id}/flow", summary="Abort the running flow of a device")
async def abort_flow(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> P.FlowRun:
    B.required_minimum_role(
        db, user, C.UserRoles.Reloader, "You need to be at least RELOADER!"
    )

    device = await B.get_device(db, id)
    B.require_site(device.site, user)

    run = await F.abort_run(db, device, user.preferred_username)
    assert run is not None
    return P.FlowRun.model_validate(run)


@device.get("/{id}/flows", summary="Flow history of a device (newest first)")
async def read_flows(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
    n: int = Query(default=20, ge=1, le=1000),
) -> list[P.FlowRun]:
    device = await B.get_device(db, id)
    B.require_site(device.site, user)

    return await F.get_runs(db, device.id, n)


@device.post("/{id}/claim", summary="Claim a device: start the deploy flow")
async def claim_device(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> P.FlowRun:
    """
    Starts the default N_DAY flow. Only possible after the onboarding
    (lifecycle state ZERO_DAY_DONE) or for a re-deploy (PROVISIONED).
    """
    B.required_minimum_role(
        db, user, C.UserRoles.NetboxConfig, "You need to be at least NETBOXCONFIG!"
    )

    device = await B.get_device(db, id)
    B.require_site(device.site, user)
    F.check_claimable(device)

    template = await F.get_default_template(db, C.FlowKind.N_DAY)
    if template is None:
        raise NotFoundError(MSG.FLOW.NO_DEFAULT_TEMPLATE.format(kind=C.FlowKind.N_DAY))
    await F.require_works(db, user, F.step_works(template.steps))

    run = await F.claim(db, device, user.preferred_username)
    return P.FlowRun.model_validate(run)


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

    return await F.device_out(db, device)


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
