from typing import Annotated
from uuid import UUID

import anyio
import netboxcustom as nbc
import pynetbox
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session

from .. import constants as C
from ..authenticate import authenticate_user
from ..config import config
from ..crud import base as B
from ..crud import device as dev
from ..crud import site as S
from ..database import get_db
from ..exceptions import NotFoundError
from ..helper import files as fh
from ..helper.netbox import get_nb, load_netbox_config
from ..models import database_models as D
from ..models import pydantic_models as P

download = APIRouter(prefix="/download")


@download.get(
    "/default",
    summary=f"Download default config file '{config.DEFAULT_CONFIG_FILE}'",
    description="Used by API client to display the file to the user.",
)
def get_default_config_list(
    db: Annotated[Session, Depends(get_db)],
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
def get_default_config(
    db: Annotated[Session, Depends(get_db)],
    uuid_str: str,
):
    uuid_str = str(UUID(uuid_str))

    try:
        device = dev.exists_device_byUUID(db, uuid_str)
    except NotFoundError as e:
        return Response(
            f"{e.message}",
            media_type="text/plain",
            # headers={"Content-Disposition": 'attachment; filename="example.txt"'},
            headers={"Content-Disposition": f"filename={uuid_str}"},
        )

    # bollox -> der Codeblock wird nie erreicht!

    # if not device:
    #     return Response(
    #         "Device not found!",
    #         media_type="text/plain",
    #         # headers={"Content-Disposition": 'attachment; filename="example.txt"'},
    #         headers={"Content-Disposition": f"filename={uuid_str}"},
    #     )

    if device.work not in (C.PnpWork.DEFAULT_CONFIG, C.PnpWork.NETBOX_CONFIG):
        return Response(
            "You are not allowed to download this configuration!",
            media_type="text/plain",
            # headers={"Content-Disposition": 'attachment; filename="example.txt"'},
            headers={"Content-Disposition": f"filename={uuid_str}"},
        )

    filename = str(config.DEFAULT_CONFIG_FILE_FULL)

    return FileResponse(
        filename,
        media_type="text/plain",
        content_disposition_type=f"'filename=\"{uuid_str}\"'",
    )

    # return Response(
    #     config_text,
    #     media_type="text/plain",
    #     # headers={"Content-Disposition": 'attachment; filename="example.txt"'},
    #     headers={"Content-Disposition": f'filename="{uuid_str}"'},
    # )


#
# https://anyio.readthedocs.io/en/stable/fileio.html#asynchronous-path-operations
#


@download.get(
    "/config/id/{id}",
    description="Download a netbox rendered configuration. ID is the database device id. Not the netbox id!",
)
def get_config_id(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    nb: Annotated[pynetbox.api, Depends(get_nb)],
    id: int,
) -> P.DeviceConfig:

    B.require_role(db, user, [C.UserRoles.Admin, C.UserRoles.NetboxConfig])

    device: D.Device = B.get_device(
        db, device_id=id, detailed_message="/netbox/config/<id>"
    )

    B.require_site(device.site, user)

    return load_netbox_config(nb, device.hostname, device.serial_number)


@download.get(
    "/config/uuid/{uuid_str}",
    summary="Used by pnp device to download a netbox rendered configuration.",
    description="only used during pnp process",
)
def get_netbox_config(
    db: Annotated[Session, Depends(get_db)],
    nb: Annotated[pynetbox.api, Depends(get_nb)],
    uuid_str: str,
):

    uuid_str = str(UUID(uuid_str))

    try:
        device = dev.exists_device_byUUID(db, uuid_str)
    except NotFoundError as e:
        return Response(
            f"{e.message}",
            media_type="text/plain",
            # headers={"Content-Disposition": 'attachment; filename="example.txt"'},
            headers={"Content-Disposition": f"filename={uuid_str}"},
        )

    if device.work not in (C.PnpWork.DEFAULT_CONFIG, C.PnpWork.NETBOX_CONFIG):
        return Response(
            "You are not allowed to download this configuration!",
            media_type="text/plain",
            # headers={"Content-Disposition": 'attachment; filename="example.txt"'},
            headers={"Content-Disposition": f"filename={uuid_str}"},
        )

    config_text = nbc.get_rendered_config_bySerial(
        nb, serial_number=device.serial_number
    )

    return Response(
        config_text,
        media_type="text/plain",
        # headers={"Content-Disposition": 'attachment; filename="example.txt"'},
        headers={"Content-Disposition": f"filename={uuid_str}"},
    )


@download.get(
    "/binary",
    response_class=StreamingResponse,
    summary="Binary download and stream test",
    description="Sends a binary files for test downloads!",
)
async def download_file():
    # def iterfile():
    #     with open("./static/image.bin", "rb") as f:
    #         while chunk := f.read(1024 * 1024):  # 1 MB
    #             yield chunk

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
def get_netbox_liste_list(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    request: Request,
) -> P.DetailReturn:

    B.require_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="You need to be Admin to update the netbox site list!",
    )

    return S.sync_sites_with_netbox(db)
