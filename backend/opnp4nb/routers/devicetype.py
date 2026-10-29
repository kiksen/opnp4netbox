from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..config import config
from ..crud import base as B
from ..crud import model_type as MT
from ..crud import system_log as system_log
from ..dependencies import get_db, get_inventory_adapter
from ..helper.print import print as print
from ..messages import MSG
from ..models import database_models as D
from ..models import pydantic_models as P
from ..ports.inventory_port import InventoryPort

devicetype = APIRouter(prefix="/devicetype")


def _with_image_server(model_type: D.ModelType) -> P.DeviceType:
    ret = MT.to_device_type(model_type)
    ret.image_server = make_url(config.IMAGE_SERVER).render_as_string(
        hide_password=True
    )
    return ret


@devicetype.get(
    "",
    summary="List all device types",
    description="Returns all device types with firmware information (synced from Netbox).",
)
async def get_device_types(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.DeviceType]:

    B.required_minimum_role(db, user, C.UserRoles.Updater)

    return [_with_image_server(mt) for mt in await MT.get_all_model_types(db)]


# registered before /{deviceType}, otherwise "sync" would be taken as a name
@devicetype.put(
    "/sync",
    summary="Sync the device types with netbox",
    description="Reads firmware filename and target version of all known device types from Netbox.",
)
async def sync_device_types(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    nb: Annotated[InventoryPort, Depends(get_inventory_adapter)],
) -> list[P.DeviceType]:

    B.required_minimum_role(
        db, user, C.UserRoles.Admin, detailed_message="sync device types with netbox"
    )

    model_types = await MT.sync_model_types(db, nb)

    await system_log.add_user_log(
        db, user, MSG.MODEL_TYPE.LOG_SYNCED.format(count=len(model_types))
    )

    return [_with_image_server(mt) for mt in model_types]


@devicetype.get(
    "/{deviceType}",
    summary="Get a single device type",
    description="Returns firmware information for a specific device type.",
)
async def get_device_type(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    deviceType: str,
) -> P.DeviceType:

    B.required_minimum_role(db, user, C.UserRoles.Updater)

    return _with_image_server(await MT.get_model_type(db, deviceType))
