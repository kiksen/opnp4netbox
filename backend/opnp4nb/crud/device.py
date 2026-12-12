import secrets
from datetime import datetime, timedelta, timezone
from typing import Sequence
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import String, case, cast, func, select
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
from ..helper.stack_prio import plan_stack_prio
from ..messages import MSG
from ..models import database_models as D
from ..models import flow_models as FM
from ..models import pydantic_models as P
from ..models import work_parameter_models as WP
from ..models.pnp_models import (
    PnpDeviceInfoResponse,
    PnpResponseT,
    PnpStackInfo,
)
from ..ports.inventory_port import InventoryPort


def _escape_like(value: str) -> str:
    """Escapes the LIKE wildcards of a value (use with ESCAPE '\\')."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


async def _find_device_by_stack_member(
    db: AsyncSession, serial: str
) -> D.Device | None:
    """
    Finds the device which has `serial` as a member in deviceinfo.stack_info.

    The text search only narrows down the candidates: the serial is searched
    including its JSON quotes (no longer serial can match), the exact member
    comparison happens afterwards.
    """
    pattern = f'%"{_escape_like(serial)}"%'
    query = select(D.Device).where(
        cast(D.Device.deviceinfo, String).like(pattern, escape="\\")
    )
    for candidate in (await db.execute(query)).scalars():
        stack = ((candidate.deviceinfo or {}).get("stack_info") or {}).get(
            "stack"
        ) or []
        if any(member.get("serial") == serial for member in stack):
            return candidate
    return None


async def exists_device(
    db: AsyncSession, serial: str, verbose: bool = False
) -> D.Device | None:
    """
    Finds a device by its serial number, then by a stack member serial.

    The serial number is the identity of a device. The UDI is not: its VID changes
    during the lifetime of a device (V06 -> F0 after an image install).
    """
    query = select(D.Device).where(D.Device.serial_number == serial)
    device = (await db.execute(query)).scalars().one_or_none()

    if device is None:
        # Not a known serial, but maybe the serial of another member of a known stack,
        # e.g. after the active switch of the stack changed. The row stays the same
        # (flow and logs are kept), only its serial number follows the reporting member.
        # Note: this runs before any authentication, the serial of a request is only
        # claimed by the device.
        device = await _find_device_by_stack_member(db, serial)
        if device:
            await devlog.add_log_device_id(
                db,
                device.id,
                MSG.DEVICE.SERIAL_CHANGED.format(old=device.serial_number, new=serial),
                preferred_username=C.PNP_SERVICE_USER,
            )
            device.serial_number = serial
            await db.commit()

    if verbose:
        if device:
            print(MSG.DEVICE.EXISTS_DEVICE.format(serial=serial))
        else:
            print(MSG.DEVICE.NOT_FOUND_SERIAL.format(serial=serial))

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
    if device.model_type:
        # so the next device type sync picks the model up (see crud/model_type.py)
        known = await db.scalar(
            select(D.ModelType.id).where(D.ModelType.name == device.model_type)
        )
        if known is None:
            db.add(D.ModelType(name=device.model_type))
    await db.commit()

    if verbose:
        print(
            MSG.DEVICE.CREATE_DEVICE.format(
                hostname=device.hostname,
                ip=device.ip_address,
                serial=device.serial_number,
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
        * deviceinfo (incl. software_version and this_profile)
    Used by authenticate
    """

    # device aktualisieren
    device.last_seen = datetime.now(timezone.utc)
    device.ip_address = pnpResponse.ip_address

    # if data.correlator:
    # device.correlator = pnpResponse.correlator

    if isinstance(pnpResponse, PnpDeviceInfoResponse):
        device.deviceinfo = pnpResponse.device_info

        if pnpResponse.hostname:
            device.hostname = pnpResponse.hostname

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
    existing = await exists_device(db, new_device.serial_number)
    if existing:
        return existing
    return await add_device(db, new_device)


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


def new_sid() -> str:
    return secrets.token_urlsafe(16)


def ensure_sid(device: D.Device) -> str:
    """
    Gives the device a server-side session id if it has none and returns it.
    Does not commit, the caller commits (touch_device runs in every pnp path).
    """
    if not device.sid:
        device.sid = new_sid()
    return device.sid


async def touch_device(
    db: AsyncSession,
    device: D.Device,
    ip_address: str,
    correlator: str,
    is_https: bool | None = None,
    mark_active: bool = False,
) -> None:
    """
    Used by pnp code when a request or response of the device arrived:
    updates last_seen, ip_address and correlator. The work state of the device
    lives in its flow (device.flow_run), not here.
    mark_active restarts the backoff ramp (idle_since) because the device is working.
    """
    device.last_seen = datetime.now(timezone.utc)
    if mark_active:
        device.idle_since = device.last_seen
    device.ip_address = ip_address
    device.correlator = correlator
    if is_https is not None:
        device.is_https = is_https
    await db.commit()


async def start_flow_by_user(
    db: AsyncSession,
    device: D.Device,
    user: D.User,
    flow_name: FM.FlowName,
    parameters: Sequence[WP.WorkParameters] | None = None,
) -> P.DetailReturn:
    """
    Starts a flow on a device. `parameters` holds the parameters of single steps
    (each identified by its `work`); steps without parameters use the defaults.
    Permission checks (site/flow) are done by the caller (router).
    It will not overwrite a running flow / work (ChangeError).
    """
    steps = FM.FLOWS[flow_name].steps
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

    await crud_flow.set_device_flow(db, device, flow_name, step_parameters)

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
    await crud_flow.clear_device_flow(db, device)

    await devlog.add_log_device_id(
        db,
        device.id,
        MSG.FLOW.RESET_BY_USER.format(username=user.preferred_username),
        preferred_username=user.preferred_username,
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


async def get_device_stats(
    session: AsyncSession, minutes: int, site: D.Site | None = None
) -> P.DeviceStats:
    """
    Count the devices of one site (or all sites): all, seen in the last `minutes`
    minutes (online) and in the fast phase of the backoff.
    One sql query with counters, no device rows are loaded.
    No permission checking done!
    """
    now = datetime.now(timezone.utc)
    seen_after = now - timedelta(minutes=minutes)
    fast_after = now - timedelta(hours=config.BACKOFF_FAST_HOURS)

    def count_if(condition):
        return func.coalesce(func.sum(case((condition, 1), else_=0)), 0)

    query = select(
        func.count(D.Device.id),
        count_if(D.Device.last_seen >= seen_after),
        count_if(func.coalesce(D.Device.idle_since, D.Device.first_seen) >= fast_after),
    )
    if site:
        query = query.where(D.Device.site_id == site.id)

    total, online, fast_phase = (await session.execute(query)).one()

    # without backoff every device is answered with BYE and calls back quickly
    if not config.BACKOFF_ENABLE:
        fast_phase = total

    return P.DeviceStats(
        total=total, online=online, fast_phase=fast_phase, generated_at=now
    )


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
        select(D.Device.model_type)
        .distinct()
        .where(D.Device.model_type.isnot(None))
        .order_by(D.Device.model_type)
    )
    result = await db.execute(query)
    return list(result.scalars().all())


async def preview_stack_prio(
    device: D.Device, nb: InventoryPort
) -> FM.StackPrioPreview:
    """
    Show what the flow STACK_PRIO would do, without starting it: compare the stack of the
    last device information with the virtual chassis in netbox (same plan as the flow).
    """
    if not device.is_stack:
        raise WrongValueError(MSG.FLOW.NOT_A_STACK.format(serial=device.serial_number))

    nb_device = await nb.device_exists(device.serial_number)
    if nb_device is None:
        raise NotFoundError(
            MSG.FLOW.NO_NETBOX_DEVICE.format(serial=device.serial_number)
        )
    vc = await nb.get_vc_members(nb_device["id"])

    stack_info = PnpStackInfo.model_validate(
        (device.deviceinfo or {}).get("stack_info") or {}
    )
    plan = plan_stack_prio(stack_info.stack, vc)
    return FM.StackPrioPreview(
        changes=[
            FM.StackPrioChangeInfo(
                switch=c.switch, current=c.current, target=c.target, command=c.command
            )
            for c in plan.changes
        ],
        problem=plan.problem,
    )
