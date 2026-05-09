from datetime import datetime
from typing import Sequence

from rich import print as print
from sqlalchemy import delete, select
from sqlalchemy.exc import OperationalError, PendingRollbackError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import noload, selectinload

from .. import constants as C
from ..config import config
from ..crud import base as B
from ..exceptions import ChangeError, NotFoundError
from ..helper.logging_config import logger
from ..models import database_models as D
from ..models import pydantic_models as P
from ..models.pnp_models import WorkBaseData, WorkRequestData, WorkResponseData


async def exists_device(
    db: AsyncSession, data: WorkRequestData | WorkResponseData, verbose: bool = False
) -> D.Device | None:
    """
    Checks if an device/device exists in the database!
    """
    # noload -> logs werden nicht gebraucht, only two sql querys statt vier!
    # Logs werden nur von einem Endpunkt gelese und dort über device_id angesprochen
    query = (
        select(D.Device).where(D.Device.udi == data.udi).options(noload(D.Device.logs))
    )
    result = await db.execute(query)
    device = result.scalars().one_or_none()

    if verbose:
        if device:
            print(f"Exists_device: {device}")
        else:
            print(f"[exists_device] Device not found! '{data.udi}'")

    return device


async def exists_device_byUDI(db: AsyncSession, udi_str: str) -> D.Device:
    """
    Checks if an device/device exists in the database!
    """
    # noload -> logs werden nicht gebraucht, only two sql querys statt vier!
    # Logs werden nur von einem Endpunkt gelese und dort über device_id angesprochen
    query = (
        select(D.Device).where(D.Device.udi == udi_str).options(noload(D.Device.logs))
    )
    result = await db.execute(query)
    device = result.scalars().one_or_none()

    if not device:
        raise NotFoundError(f"Device {udi_str} not found in database!")
    return device


async def exists_device_byUUID(
    session: AsyncSession, uuid_str: str, verbose: bool = False
) -> D.Device:
    """
    Checks if an device/device exists in the database using the UUID
    """

    query = select(D.Device).where(D.Device.uuid == uuid_str)
    result = await session.execute(query)
    device = result.scalars().one_or_none()

    if not device:
        raise NotFoundError(f"device using {uuid_str} not found!")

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
            f"Lege neues Device an: {device.hostname} / {device.ip_address} / {device.udi}"
        )

    return device


async def update_device(
    session: AsyncSession,
    device: D.Device,
    data: WorkRequestData | WorkResponseData,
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
    device.last_seen = datetime.now()
    device.ip_address = data.ip_address

    # if data.correlator:
    device.correlator = data.correlator

    # wenn Data is a Reponse Data Object
    if isinstance(data, WorkResponseData):
        if data.response_result:
            device.last_work_response_str = data.response_result

        if data.response_urn:
            device.last_work_response_urn = data.response_urn

        if data.response_urn == C.URN_DEVICEINFO:
            if data.hostname:
                device.hostname = data.hostname

            if data.software_version:
                device.software_version = data.software_version

            if data.pnp_profile_name:
                device.pnp_profile_name = data.pnp_profile_name

    if verbose:
        print(f"{message}Aktualisieres Device: {device} ")

    try:
        await session.commit()
    except OperationalError:
        logger.warning("Database locked!")
    except PendingRollbackError:
        logger.warning("PendingRollbackError: device was already gone. {data.udi}")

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


async def create_or_update_device(
    db: AsyncSession, data: WorkRequestData, message: str = "", verbose: bool = False
) -> D.Device:
    """
    creates a new device or updates an existing one.
    input data :
    """
    device = await exists_device(db, data, verbose)
    if device:
        device = await update_device(db, device, data, message, verbose)
    else:
        device = await add_device(db, data.create_device(), verbose)

    return device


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
        print(f"[blue]Device found! Updating site to {site}")
    device.site = site
    await db.commit()

    return device


async def update_device_work_status(
    db: AsyncSession,
    device: D.Device,
    work: C.PnpWork,
    status: C.PnpWorkStatus,
    data: WorkBaseData,
    verbose: bool = False,
) -> None:
    """
    This function is used by pnp code to update the work status when new work is send or received.
    """
    # device aktualisieren
    device.last_seen = datetime.now()
    device.ip_address = data.ip_address

    # if data.correlator:
    device.correlator = data.correlator

    device.work = work
    device.work_status = status
    await db.commit()
    await db.refresh(device)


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
            f"Anther work is currently executed! {device.work}->{device.work_status}"
        )
    else:
        device.work = work
        device.work_status = C.PnpWorkStatus.WAITING
        await db.commit()

        logger.info(
            f"User {user.preferred_username} sets {device.serial_number}/{device.model_type} from {before_work} to {device.work}/{device.work_status}"
        )
    # Result ist nur ein Teil der return_message. mode=json wird gebraucht um alle Objekte die datetime auch als "json/text" auszugeben.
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


async def get_all_devices(session: AsyncSession, user_oid: str) -> list[P.Device]:
    """
    Read all sites from database.
    """

    query = select(D.Device)
    result = await session.execute(query)
    devices = result.scalars().all()

    return [P.Device.model_validate(device) for device in devices]


async def delete_device(db: AsyncSession, device: D.Device) -> D.Device:
    """
    Delete a specific device.
    Admin can delete every device.
    """
    stmt = delete(D.DeviceLog).where(D.DeviceLog.device_id == device.id)
    await db.execute(stmt)
    await db.delete(device)
    await db.commit()

    return device


async def fix_lost_devices(db: AsyncSession) -> P.DetailReturn:
    """
    Iterate through all devices and check whether they are associated with a site in the database.
    """
    fixed_device_list: list[str] = list()

    query = select(D.Site).where(D.Site.slug == config.NETBOX.DEFAULT_SITE)
    result = await db.execute(query)
    default_site = result.scalars().one_or_none()

    if not default_site:
        raise NotFoundError(f"{config.NETBOX.DEFAULT_SITE} not found! Fix this!")

    query = select(D.Device)
    result = await db.execute(query)
    device_list: Sequence[D.Device] = result.scalars().all()

    # fix null devices
    for device in device_list:
        if not device.site_id:
            device.site = default_site
            await db.commit()
            fixed_device_list.append(device.hostname)

        pass

    if len(fixed_device_list) == 0:
        message = "No devices wihtout a site assigned found!"
    else:
        message = f"Fixed: {len(fixed_device_list)} - {','.join(fixed_device_list)}"

    return P.return_message(message)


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


async def add_log(db: AsyncSession, log: D.DeviceLog):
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
):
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
