from datetime import datetime
from typing import Sequence
from uuid import UUID

from rich import print as print
from sqlalchemy import distinct, select
from sqlalchemy.exc import OperationalError, PendingRollbackError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import noload, selectinload

from .. import constants as C
from ..config import config
from ..crud import base as B
from ..exceptions import ChangeError, NotFoundError
from ..helper.logging_config import logger
from ..messages import MSG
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
        select(D.Device)
        .where(D.Device.udi == data.udi)
        .options(noload(D.Device.logs), noload(D.Device.site))
    )
    result = await db.execute(query)
    device = result.scalars().one_or_none()

    if verbose:
        if device:
            print(MSG.DEVICE.EXISTS_DEVICE.format(device=device))
        else:
            print(MSG.DEVICE.NOT_FOUND_UDI.format(udi=data.udi))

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
        print(MSG.DEVICE.UPDATE_DEVICE.format(message=message, device=device))

    try:
        await session.commit()
    except OperationalError:
        logger.warning(MSG.DEVICE.DB_LOCKED)
    except PendingRollbackError:
        logger.warning(MSG.DEVICE.PENDING_ROLLBACK.format(udi=data.udi))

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
        print(MSG.DEVICE.UPDATING_SITE.format(site=site))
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
    # - not needed - will cause reload of *.sites *.role.works -> await db.refresh(device)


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
        device.work = work
        device.work_status = C.PnpWorkStatus.WAITING
        await db.commit()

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


async def fix_lost_devices(db: AsyncSession) -> P.DetailReturn:
    """
    Iterate through all devices and check whether they are associated with a site in the database.
    """
    fixed_device_list: list[str] = list()

    query = select(D.Site).where(D.Site.slug == config.NETBOX.DEFAULT_SITE)
    result = await db.execute(query)
    default_site = result.scalars().one_or_none()

    if not default_site:
        raise NotFoundError(
            MSG.DEVICE.DEFAULT_SITE_NOT_FOUND.format(site=config.NETBOX.DEFAULT_SITE)
        )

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
