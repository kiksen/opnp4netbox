from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Sequence
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import distinct, select
from sqlalchemy.exc import OperationalError, PendingRollbackError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .. import constants as C
from ..config import config
from ..crud import base as B
from ..crud import device_log as devlog
from ..crud import flow as crud_flow
from ..exceptions import ChangeError, NotFoundError, WrongValueError
from ..helper.logging_config import logger
from ..helper.print import print as print
from ..messages import MSG
from ..models import database_models as D
from ..models import pydantic_models as P
from ..models import work_parameter_models as WP
from ..models.pnp_models import (
    PnpDeviceInfoResponse,
    PnpResponseT,
)


async def exists_device(
    db: AsyncSession, udi: str, verbose: bool = False
) -> D.Device | None:
    """
    Checks if an device/device exists in the database!
    """
    query = select(D.Device).where(D.Device.udi == udi)
    result = await db.execute(query)
    device = result.scalars().one_or_none()

    if verbose:
        if device:
            print(MSG.DEVICE.EXISTS_DEVICE.format(udi=udi))
        else:
            print(MSG.DEVICE.NOT_FOUND_UDI.format(udi=udi))

    return device


async def exists_device_byUDI(db: AsyncSession, udi_str: str) -> D.Device:
    """
    Checks if an device/device exists in the database!
    """
    query = select(D.Device).where(D.Device.udi == udi_str)
    result = await db.execute(query)
    device = result.scalars().one_or_none()

    if not device:
        raise NotFoundError(MSG.DEVICE.NOT_FOUND_BY_UDI.format(udi=udi_str))
    return device


async def exists_device_byUUID(
    session: AsyncSession, uuid_value: UUID, verbose: bool = False
) -> D.Device:
    """
    Checks if an device/device exists in the database using the UUID
    """

    query = select(D.Device).where(D.Device.uuid == uuid_value)
    result = await session.execute(query)
    device = result.scalars().one_or_none()

    if not device:
        raise NotFoundError(MSG.DEVICE.NOT_FOUND_BY_UUID.format(uuid=uuid_value))

    return device


async def add_device(
    db: AsyncSession, device: D.Device, verbose: bool = False
) -> D.Device:
    """
    Adds an pnp/device device
    """
    db.add(device)
    await db.commit()

    if verbose:
        print(
            MSG.DEVICE.CREATE_DEVICE.format(
                hostname=device.hostname, ip=device.ip_address, udi=device.udi
            )
        )

    return device


async def update_device(
    session: AsyncSession,
    device: D.Device,
    pnpResponse: PnpResponseT,
    message: str = "",
    verbose: bool = False,
) -> D.Device:
    """
    update_device is called to update a device after a work-request or work-response arrived!

    It always updates:
        * IP
        * last_seen (datetime)

    If data contains urn:cisco:pnp:device-info information the following is updated:
        * hostname
        * sofware_version
        * pnp-profile name
        *
    Used by authenticate
    """

    # device aktualisieren
    device.last_seen = datetime.now(timezone.utc)
    device.ip_address = pnpResponse.ip_address

    # if data.correlator:
    # device.correlator = pnpResponse.correlator

    # maximum length 255 chars
    device.last_work_response_str = (
        pnpResponse.response_result[:255]
        if len(pnpResponse.response_result) > 255
        else pnpResponse.response_result
    )

    if pnpResponse.response_urn:
        device.last_work_response_urn = pnpResponse.response_urn

    if isinstance(pnpResponse, PnpDeviceInfoResponse):
        if pnpResponse.hostname:
            device.hostname = pnpResponse.hostname

        if pnpResponse.software_version:
            device.software_version = pnpResponse.software_version

        if pnpResponse.pnp_profile_name:
            device.pnp_profile_name = pnpResponse.pnp_profile_name

    if verbose:
        print(MSG.DEVICE.UPDATE_DEVICE.format(message=message, device=device))

    try:
        await session.commit()
    except OperationalError:
        logger.warning(MSG.DEVICE.DB_LOCKED)
    except PendingRollbackError:
        logger.warning(MSG.DEVICE.PENDING_ROLLBACK.format(udi=pnpResponse.udi))

    return device


async def create_device_if_needed(db: AsyncSession, new_device: D.Device) -> D.Device:
    """
    creates a new device if it doesn't exist
    input data : D.device object
    """
    try:
        new_device = await exists_device_byUDI(db, new_device.udi)
    except NotFoundError:
        # device not found, create!
        new_device = await add_device(db, new_device)

    return new_device


# async def create_or_update_device(
#     db: AsyncSession,
#     pnpResponse: PnpResponseT,
#     message: str = "",
#     verbose: bool = False,
# ) -> D.Device:
#     """
#     creates a new device or updates an existing one.
#     input data :
#     """
#     device = await exists_device(db, pnpResponse.udi, verbose)
#     if device:
#         device = await update_device(db, device, pnpResponse, message, verbose)
#     else:
#         device = await add_device(db, pnpResponse.create_device(), verbose)

#     return device


async def update_device_site_by_siteSlug2(
    db: AsyncSession, device: D.Device, site_slug: str, verbose: bool = False
) -> D.Device:
    """
    assigns a new site to a device. Needs a device database object
    Input: site_slug
    """

    site = await B.get_site(
        db, site_slug, detailed_message="update_device_site_siteSlug", verbose=verbose
    )

    if verbose:
        print(MSG.DEVICE.UPDATING_SITE.format(site=site))
    device.site = site
    await db.commit()

    return device


async def update_device_work_status(
    db: AsyncSession,
    device: D.Device,
    work: C.PnpWork,
    status: C.PnpWorkStatus,
    ip_address: str,
    correlator: str,
    work_parameters: dict | None = None,
    verbose: bool = False,
) -> None:
    """
    This function is used by pnp code to update the work status when new work is send or received.
    work_parameters is only passed by callers that trigger work on their own
    (e.g. the zero-touch auto-provisioning path) - other callers leave it out
    and the device's existing work_parameters are left untouched.
    """
    # device aktualisieren
    device.last_seen = datetime.now(timezone.utc)
    device.ip_address = ip_address

    # if data.correlator:
    device.correlator = correlator

    device.work = work
    device.work_status = status
    if work_parameters is not None:
        device.work_parameters = work_parameters
    await db.commit()
    # - not needed - will cause reload of *.sites *.role.works -> await db.refresh(device)


async def _start_flow(
    db: AsyncSession,
    device: D.Device,
    flow_name: C.FlowName,
    step_parameters: Mapping[C.PnpWork, BaseModel] | None = None,
) -> None:
    """
    Starts the flow on the device (permission already checked).
    The device picks up the first step with its next WORK-REQUEST.
    `step_parameters` are given to the steps of that work, the others use the defaults.
    """
    flow = await crud_flow.set_device_flow(
        db, device, flow_name, step_parameters, commit=False
    )
    step = flow.current
    device.work = step.work if step else C.PnpWork.BYE
    device.work_parameters = step.parameters if step else None
    device.work_status = C.PnpWorkStatus.WAITING
    await db.commit()


async def _start_user_flow(
    db: AsyncSession,
    device: D.Device,
    work: C.PnpWork,
    parameters: BaseModel | None = None,
) -> None:
    """Legacy set-work path: starts the flow with the same name as the work."""
    await _start_flow(
        db,
        device,
        crud_flow.flow_for_work(work),
        {work: parameters} if parameters is not None else None,
    )


async def start_flow_by_user(
    db: AsyncSession,
    device: D.Device,
    user: D.User,
    flow_name: C.FlowName,
    parameters: Sequence[WP.WorkParameters] | None = None,
) -> P.DetailReturn:
    """
    Starts a flow on a device. `parameters` holds the parameters of single steps
    (each identified by its `work`); steps without parameters use the defaults.
    Permission checks (site/flow) are done by the caller (router).
    It will not overwrite a running flow / work (ChangeError).
    """
    steps = C.FLOWS[flow_name].steps
    step_parameters: dict[C.PnpWork, BaseModel] = {}
    for p in parameters or []:
        if p.work not in steps:
            raise WrongValueError(
                MSG.FLOW.STEP_NOT_IN_FLOW.format(
                    work=p.work.value,
                    flow=flow_name.value,
                    steps=[w.value for w in steps],
                )
            )
        step_parameters[p.work] = p

    await _start_flow(db, device, flow_name, step_parameters)

    await devlog.add_log_device_id(
        db,
        device.id,
        MSG.FLOW.STARTED_BY_USER.format(
            flow=flow_name.value, username=user.preferred_username
        ),
        preferred_username=user.preferred_username,
    )
    result = P.Device.model_validate(device).model_dump(mode="json")
    return P.return_message(result=result)


async def reset_flow_by_user(
    db: AsyncSession, device: D.Device, user: D.User
) -> P.DetailReturn:
    """Removes the flow of the device and sets it back to idle (BYE)."""
    if device.work_status == C.PnpWorkStatus.WORKING:
        raise ChangeError(
            MSG.DEVICE.WORK_IN_PROGRESS.format(
                work=device.work, status=device.work_status
            )
        )
    await crud_flow.clear_device_flow(db, device, commit=False)
    device.work = C.PnpWork.BYE
    device.work_parameters = None
    device.work_status = C.PnpWorkStatus.WAITING
    await db.commit()

    await devlog.add_log_device_id(
        db,
        device.id,
        MSG.FLOW.RESET_BY_USER.format(username=user.preferred_username),
        preferred_username=user.preferred_username,
    )
    result = P.Device.model_validate(device).model_dump(mode="json")
    return P.return_message(result=result)


async def update_device_work_status_byUser(
    db: AsyncSession,
    device: D.Device,
    user: D.User,
    work: C.PnpWork,
    verbose: bool = False,
) -> P.DetailReturn:
    """
    update device work check if the user is allowd to change the device using the attached site.
    It will not overwrite overwrite work if work_status == WORKING.
    """
    before_work = f"{device.work}/{device.work_status}"

    if device.work_status == C.PnpWorkStatus.WORKING:
        raise ChangeError(
            MSG.DEVICE.WORK_IN_PROGRESS.format(
                work=device.work, status=device.work_status
            )
        )
    else:
        await _start_user_flow(db, device, work)

        logger.info(
            MSG.DEVICE.WORK_SET.format(
                username=user.preferred_username,
                serial=device.serial_number,
                model=device.model_type,
                before=before_work,
                work=device.work,
                status=device.work_status,
            )
        )
    # Result ist nur ein Teil der return_message. mode=json wird gebraucht um alle Objekte die datetime auch als "json/text" auszugeben.
    result = P.Device.model_validate(device).model_dump(mode="json")

    return P.return_message(result=result)


async def set_device_work(
    db: AsyncSession,
    device: D.Device,
    user: D.User,
    parameters: WP.WorkParameters | None,
    verbose: bool = False,
) -> P.DetailReturn:
    """
    Sets new work and its parameters on a device via the WorkType discriminator payload.
    Permission checks (site/work) are done by the caller (router).
    parameters=None resets the device back to idle (BYE), clearing work_parameters.
    It will not overwrite work if work_status == WORKING.
    """
    before_work = f"{device.work}/{device.work_status}"

    if device.work_status == C.PnpWorkStatus.WORKING:
        raise ChangeError(
            MSG.DEVICE.WORK_IN_PROGRESS.format(
                work=device.work, status=device.work_status
            )
        )

    if parameters is None:
        await crud_flow.clear_device_flow(db, device, commit=False)
        device.work = C.PnpWork.BYE
        device.work_parameters = None
        device.work_status = C.PnpWorkStatus.WAITING
        await db.commit()
    else:
        await _start_user_flow(db, device, parameters.work, parameters)

    logger.info(
        MSG.DEVICE.WORK_SET.format(
            username=user.preferred_username,
            serial=device.serial_number,
            model=device.model_type,
            before=before_work,
            work=device.work,
            status=device.work_status,
        )
    )

    result = P.Device.model_validate(device).model_dump(mode="json")

    return P.return_message(result=result)


async def get_devices_for_siteSlug(
    session: AsyncSession, site_slug: str
) -> list[P.Device]:
    """
    Read all sites from database for a specific user.
    No permission checking done!
    """
    site = await B.get_site(
        session, site_slug, detailed_message="get_device_for_siteSlug"
    )

    query = (
        select(D.Device)
        .where(D.Device.site == site)
        .options(selectinload(D.Device.site))
    )
    result = await session.execute(query)
    devices = result.scalars().all()

    return [P.Device.model_validate(dev) for dev in devices]


async def get_all_devices(session: AsyncSession) -> list[P.Device]:
    """
    Read all sites from database.
    """

    query = select(D.Device)
    result = await session.execute(query)
    devices = result.scalars().all()

    return [P.Device.model_validate(device) for device in devices]


async def delete_device(db: AsyncSession, device: D.Device) -> D.Device:
    """
    Delete a specific device including all logs. (check device database model)
    """

    # stmt = delete(D.DeviceLog).where(D.DeviceLog.device_id == device.id)
    # await db.execute(stmt)
    await db.delete(device)
    await db.commit()

    return device


async def delete_devices(db: AsyncSession, devices: list[D.Device]) -> list[D.Device]:
    """
    Delete multiple devices in a single transaction.
    """

    for device in devices:
        await db.delete(device)
    await db.commit()

    return devices


async def fix_lost_devices(db: AsyncSession) -> P.DetailReturn:
    """
    Iterate through all devices and check whether they are associated with a site in the database.
    """
    fixed_device_list: list[str] = list()

    query = select(D.Site).where(D.Site.slug == config.NETBOX.DEFAULT_SITE_SLUG)
    result = await db.execute(query)
    default_site_slug = result.scalars().one_or_none()

    if not default_site_slug:
        raise NotFoundError(
            MSG.DEVICE.DEFAULT_SITE_SLUG_NOT_FOUND.format(
                site=config.NETBOX.DEFAULT_SITE_SLUG
            )
        )

    query = select(D.Device)
    result = await db.execute(query)
    device_list: Sequence[D.Device] = result.scalars().all()

    # fix null devices
    for device in device_list:
        if not device.site_id:
            device.site = default_site_slug
            await db.commit()
            fixed_device_list.append(device.hostname)

        pass

    if len(fixed_device_list) == 0:
        message = MSG.DEVICE.FIX_DEVICES_NONE
    else:
        message = MSG.DEVICE.FIX_DEVICES_FIXED.format(
            count=len(fixed_device_list), devices=",".join(fixed_device_list)
        )

    return P.return_message(message)


async def get_all_model_types(db: AsyncSession) -> list[str]:
    query = (
        select(distinct(D.Device.model_type))
        .where(D.Device.model_type.isnot(None))
        .order_by(D.Device.model_type)
    )
    result = await db.execute(query)
    return list(result.scalars().all())
