from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import config
from ..crud import device as dev
from ..exceptions import NotFoundError, WrongValueError
from ..helper.print import print as print
from ..messages import MSG
from ..models import database_models as D
from ..models import pydantic_models as P
from ..ports.inventory_port import InventoryPort


def to_device_type(model_type: D.ModelType) -> P.DeviceType:
    return P.DeviceType(
        device_type=model_type.name,
        firmware_custom_field=config.NETBOX.CF_FIRMWARE_FILENAME,
        firmware_filename=model_type.firmware_filename,
        firmware_version=model_type.firmware_version,
        platform=model_type.platform,
        flash=model_type.flash,
        error=model_type.error,
        in_netbox=model_type.in_netbox,
        synced_at=model_type.synced_at,
    )


async def get_all_model_types(db: AsyncSession) -> list[D.ModelType]:
    result = await db.execute(select(D.ModelType).order_by(D.ModelType.name))
    return list(result.scalars().all())


async def get_model_type(db: AsyncSession, name: str) -> D.ModelType:
    result = await db.execute(select(D.ModelType).where(D.ModelType.name == name))
    model_type = result.scalars().one_or_none()

    if not model_type:
        raise NotFoundError(MSG.MODEL_TYPE.NOT_FOUND.format(name=name))

    return model_type


async def get_firmware_for_model(db: AsyncSession, name: str) -> D.ModelType:
    """
    The row render_image works with. No netbox involved.
    """
    model_type = await get_model_type(db, name)

    if not model_type.firmware_filename:
        raise WrongValueError(MSG.MODEL_TYPE.NO_FIRMWARE.format(name=name))

    return model_type


async def sync_model_types(
    db: AsyncSession, nb: InventoryPort, verbose: bool = False
) -> list[D.ModelType]:
    """
    Reads firmware filename / version of every known model_type from netbox.
    A model_type netbox can not resolve keeps its last known values, only
    in_netbox and error change. UnreachbleError of netbox goes up untouched.
    """
    known = {mt.name: mt for mt in await get_all_model_types(db)}
    names = set(known) | set(await dev.get_all_model_types(db))

    results = await nb.get_device_types_by_names(
        sorted(names),
        config.NETBOX.CF_FIRMWARE_FILENAME,
        config.NETBOX.CF_FIRMWARE_VERSION,
    )

    now = datetime.now(timezone.utc)
    for result in results:
        model_type = known.get(result.device_type)
        if model_type is None:
            model_type = D.ModelType(name=result.device_type)
            db.add(model_type)
            known[result.device_type] = model_type

        model_type.synced_at = now
        model_type.error = result.error or ""
        model_type.in_netbox = not result.error
        if not result.error:
            model_type.firmware_filename = result.firmware_filename or ""
            model_type.firmware_version = result.firmware_version or ""
            model_type.platform = result.platform or ""
            model_type.flash = result.flash or ""

    await db.commit()

    if verbose:
        print(MSG.MODEL_TYPE.LOG_SYNCED.format(count=len(results)))

    return await get_all_model_types(db)
