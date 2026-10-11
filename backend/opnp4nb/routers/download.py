from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..crud import base as B
from ..crud import config_file as CF
from ..crud import device as dev
from ..dependencies import get_db, get_inventory_adapter
from ..exceptions import NotFoundError
from ..messages import MSG
from ..models import database_models as D
from ..models import pydantic_models as P
from ..ports.inventory_port import InventoryPort

download = APIRouter(prefix="/download")


# @download.get(
#     "/super/{filename}",
#     summary="test",
#     description="only used during pnp process",
# )
# async def download_test(
#     filename: str,
# ):

#     config_text = "hostname pnpyear" + "\n" + "end"


#     return Response(
#         config_text,
#         media_type="text/plain",
#         headers={"Content-Disposition": f"filename={filename}"},
#     )

@download.get(
    "/default/{uuid_str}",
    summary="Download endpoint for a pnp deivce. Only used by a device!",
    description="Only used by device!",
)
async def get_default_config(
    db: Annotated[AsyncSession, Depends(get_db)],
    uuid_str: str,
):
    uuid_obj = UUID(uuid_str)
    uuid_str = str(uuid_obj)
    print(uuid_str)
    try:
        device = await dev.exists_device_byUUID(db, uuid_obj)
    except NotFoundError as e:
        return Response(
            f"{e.message}",
            media_type="text/plain",
            headers={"Content-Disposition": f"filename={uuid_str}"},
        )

    # Config download is only allowed if the current work is DEFAULT or NETBOX_CONFIG
    # and status C.PnpWork.Status == Working -> needs work
    if (
        device.work not in (C.PnpWork.DEFAULT_CONFIG)
        and device.work_status == C.PnpWorkStatus.WORKING
    ):
        return Response(
            "You are not allowed to download this configuration!",
            media_type="text/plain",
            headers={"Content-Disposition": f"filename={uuid_str}"},
        )

    params = device.work_parameters or {}
    config_id = params.get("config_id")

    config_file = None

    # try to load config_id / config by id
    if config_id is not None:
        try:
            config_file = await CF.get_config_db(db, config_id)
        except NotFoundError:
            config_file = None

    # if config_id was not set
    if config_file is None:
        config_file = await CF.get_default_config_db(db)

    if config_file is None:
        return Response(
            MSG.CONFIG.NO_CONFIG_ASSIGNED,
            media_type="text/plain",
            headers={"Content-Disposition": f"filename={uuid_str}"},
        )

    content = config_file.content
    if params.get("default_interfaces", False):
        content = CF.insert_default_interfaces(content)

    return Response(
        content,
        media_type="text/plain",
        headers={"Content-Disposition": f"filename={uuid_str}"},
    )


#
# https://anyio.readthedocs.io/en/stable/fileio.html#asynchronous-path-operations
#


@download.get(
    "/config/{id}",
    description="Download a netbox rendered configuration. ID is the database device id. Not the netbox id!",
)
async def get_config_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    nb: Annotated[InventoryPort, Depends(get_inventory_adapter)],
    id: int,
) -> P.DeviceConfig:
    """
    This route is used to display the netbox config to the user
    """
    B.required_minimum_role(db, user, C.UserRoles.NetboxConfig)

    device: D.Device = await B.get_device(
        db, device_id=id, detailed_message="/netbox/config/<id>"
    )

    B.require_site(device.site, user)

    config_text = await nb.get_device_config(device.serial_number)

    return P.DeviceConfig(
        name=device.hostname, filename="rendered-config", config=config_text.split("\n")
    )


@download.get(
    "/config/uuid/{uuid_str}",
    summary="Used by pnp device to download a netbox rendered configuration.",
    description="only used during pnp process",
)
async def get_netbox_config(
    db: Annotated[AsyncSession, Depends(get_db)],
    nb: Annotated[InventoryPort, Depends(get_inventory_adapter)],
    uuid_str: str,
):

    uuid_obj = UUID(uuid_str)
    uuid_str = str(uuid_obj)

    try:
        device = await dev.exists_device_byUUID(db, uuid_obj)
    except NotFoundError as e:
        return Response(
            f"{e.message}",
            media_type="text/plain",
            headers={"Content-Disposition": f"filename={uuid_str}"},
        )

    if (
        device.work not in (C.PnpWork.NETBOX_CONFIG)
        and device.work_status == C.PnpWorkStatus.WORKING
    ):
        return Response(
            "You are not allowed to download this configuration!",
            media_type="text/plain",
            headers={"Content-Disposition": f"filename={uuid_str}"},
        )

    config_text = await nb.get_device_config(device.serial_number)

    params = device.work_parameters or {}
    if params.get("default_interfaces", False):
        config_text = CF.insert_default_interfaces(config_text)

    return Response(
        config_text,
        media_type="text/plain",
        headers={"Content-Disposition": f"filename={uuid_str}"},
    )


# @download.get(
#     "/binary",
#     response_class=StreamingResponse,
#     summary="Binary download and stream test",
#     description="Sends a binary files for test downloads!",
# )
# async def download_file():
#     async def iterfile():
#         async with await anyio.open_file("./static/image.bin", "rb") as f:
#             while buffer := await f.read(1024 * 1024):  # 1MB
#                 yield buffer

#     headers = {"Content-Disposition": 'attachment; filename="image.bin"'}

#     return StreamingResponse(
#         iterfile(),
#         headers=headers,
#         media_type="application/octet-stream",
#     )


