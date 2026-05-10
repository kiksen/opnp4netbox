from typing import Annotated
from uuid import UUID

import anyio
import netboxcustom as nbc
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..config import config
from ..crud import base as B
from ..crud import device as dev
from ..crud import site as S
from ..dependencies import get_db, get_inventory_adapter
from ..exceptions import NotFoundError
from ..helper import files as fh
from ..models import database_models as D
from ..models import pydantic_models as P
from ..ports.inventory_port import InventoryPort

download = APIRouter(prefix="/download")


@download.get(
    "/default",
    summary=f"Download default config file '{config.DEFAULT_CONFIG_FILE}'",
    description="Used by API client to display the file to the user.",
)
async def get_default_config_list(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> P.DeviceConfig:

    B.require_role(
        db,
        user,
        [C.UserRoles.Admin, C.UserRoles.DefaultConfig, C.UserRoles.NetboxConfig],
        detailed_message="You need to be Admin, DefaultConfig or NetboxConfig to fetch the default configuration!",
    )

    return fh.load_config_file(
        config.DEFAULT_CONFIG_FILE_FULL,
        "Default Configuration!",
    )


@download.get(
    "/default/{uuid_str}",
    summary="Download endpoint for a pnp deivce. Only used by a device!",
    description="Only used by device!",
)
async def get_default_config(
    db: Annotated[AsyncSession, Depends(get_db)],
    uuid_str: str,
):
    uuid_str = str(UUID(uuid_str))

    try:
        device = await dev.exists_device_byUUID(db, uuid_str)
    except NotFoundError as e:
        return Response(
            f"{e.message}",
            media_type="text/plain",
            headers={"Content-Disposition": f"filename={uuid_str}"},
        )

    if device.work not in (C.PnpWork.DEFAULT_CONFIG, C.PnpWork.NETBOX_CONFIG):
        return Response(
            "You are not allowed to download this configuration!",
            media_type="text/plain",
            headers={"Content-Disposition": f"filename={uuid_str}"},
        )

    filename = str(config.DEFAULT_CONFIG_FILE_FULL)

    return FileResponse(
        filename,
        media_type="text/plain",
        content_disposition_type=f"'filename=\"{uuid_str}\"'",
    )


#
# https://anyio.readthedocs.io/en/stable/fileio.html#asynchronous-path-operations
#


@download.get(
    "/config/id/{id}",
    description="Download a netbox rendered configuration. ID is the database device id. Not the netbox id!",
)
async def get_config_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    nb: Annotated[InventoryPort, Depends(get_inventory_adapter)],
    id: int,
) -> P.DeviceConfig:

    B.require_role(db, user, [C.UserRoles.Admin, C.UserRoles.NetboxConfig])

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

    uuid_str = str(UUID(uuid_str))

    try:
        device = await dev.exists_device_byUUID(db, uuid_str)
    except NotFoundError as e:
        return Response(
            f"{e.message}",
            media_type="text/plain",
            headers={"Content-Disposition": f"filename={uuid_str}"},
        )

    if device.work not in (C.PnpWork.DEFAULT_CONFIG, C.PnpWork.NETBOX_CONFIG):
        return Response(
            "You are not allowed to download this configuration!",
            media_type="text/plain",
            headers={"Content-Disposition": f"filename={uuid_str}"},
        )

    config_text = await nb.get_device_config(device.serial_number)

    return Response(
        config_text,
        media_type="text/plain",
        headers={"Content-Disposition": f"filename={uuid_str}"},
    )


@download.get(
    "/binary",
    response_class=StreamingResponse,
    summary="Binary download and stream test",
    description="Sends a binary files for test downloads!",
)
async def download_file():
    async def iterfile():
        async with await anyio.open_file("./static/image.bin", "rb") as f:
            while buffer := await f.read(1024 * 1024):  # 1MB
                yield buffer

    headers = {"Content-Disposition": 'attachment; filename="image.bin"'}

    return StreamingResponse(
        iterfile(),
        headers=headers,
        media_type="application/octet-stream",
    )


@download.get("/sites", summary="Synchronizes all locations with NetBox.")
async def get_netbox_liste_list(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    request: Request,
) -> P.DetailReturn:

    B.require_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="You need to be Admin to update the netbox site list!",
    )

    nb_site_list = await S.get_sites_all(db)

    await S.sync_sites_with_netbox(db, nb_site_list)

    return
