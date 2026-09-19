from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..config import config
from ..crud import base as B
from ..crud import device as dev
from ..dependencies import get_db, get_inventory_adapter
from ..helper.print import print as print
from ..models import database_models as D
from ..models import pydantic_models as P
from ..ports.inventory_port import InventoryPort

devicetype = APIRouter(prefix="/devicetype")


@devicetype.get(
    "",
    summary="List all device types",
    description="Returns all device types with firmware information from Netbox.",
)
async def get_device_types(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    nb: Annotated[InventoryPort, Depends(get_inventory_adapter)],
) -> list[P.DeviceType]:

    B.required_minimum_role(db, user, C.UserRoles.Updater)

    device_types = await dev.get_all_model_types(db)
    ret_list = await nb.get_device_types(
        device_types, config.NETBOX.CF_FIRMWARE_FILENAME
    )

    # create pydantic model - the get_device_types function doesn't return image_server
    ret_list = [P.DeviceType.model_validate(d) for d in ret_list]

    # add image_server
    for ret in ret_list:
        ret.image_server = make_url(config.IMAGE_SERVER).render_as_string(
            hide_password=True
        )
    return ret_list


@devicetype.get(
    "/{deviceType}",
    summary="Get a single device type",
    description="Returns firmware information for a specific device type from Netbox.",
)
async def get_device_type(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    nb: Annotated[InventoryPort, Depends(get_inventory_adapter)],
    deviceType: str,
) -> P.DeviceType:

    B.required_minimum_role(db, user, C.UserRoles.Updater)

    ret_list = await nb.get_device_types(
        [deviceType], config.NETBOX.CF_FIRMWARE_FILENAME
    )

    if not ret_list:
        raise HTTPException(
            status_code=404, detail=f"Device type '{deviceType}' not found."
        )

    ret = P.DeviceType.model_validate(ret_list[0])

    # add image_server
    ret.image_server = make_url(config.IMAGE_SERVER).render_as_string(
        hide_password=True
    )

    return ret
