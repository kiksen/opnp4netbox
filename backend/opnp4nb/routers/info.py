from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..config import config
from ..crud import base as B
from ..crud import system_log
from ..dependencies import get_db
from ..helper.files import get_log_directory_list
from ..models import database_models as D
from ..models import pydantic_models as P

info = APIRouter(prefix="/info")


@info.get(
    "/config",
    summary="Get's the complete configuration object. In openApi no detailed fields are shown to prevent secrets from leaking.",
    description="Show all information. dict as response_model to prevent secrets from leaking.",
    response_model=dict,
)
async def get_information(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> dict[str, Any]:

    user = B.required_minimum_role(db, user, C.UserRoles.Admin)

    result = config.model_dump()

    # Remove Tokens
    result["NETBOX"]["TOKEN"] = f"{config.NETBOX.TOKEN[0:3]}*******************"
    result["LOCAL_TOKEN"]["SECRET"] = (
        f"{config.LOCAL_TOKEN.SECRET[0]}*******************"
    )

    result["ENTRA"]["SECRET"] = "*" * 20 if config.ENTRA.SECRET else ""

    result["PNP_PASSWORD"] = (
        f"{'*' * 20}" if config.PNP_PASSWORD is not None else "None"
    )

    # Remove  secrets from URLs
    result["DATABASE_URL"] = config.DATABASE_URL.render_as_string(hide_password=True)

    # config is validated at startup, the guard is only for a value changed at runtime
    try:
        url = make_url(result["IMAGE_SERVER"])
        result["IMAGE_SERVER"] = url.render_as_string(hide_password=True)
    except ArgumentError as e:
        result["IMAGE_SERVER"] = str(e)

    result["DATABASE_PASSWORD"] = (
        f"{config.DATABASE_PASSWORD[0]}**********"
        if config.DATABASE_PASSWORD
        else "<no password>"
    )

    return result


@info.get(
    "/system/logs",
    summary="Get last 20 logs",
)
async def read_last_system_logs(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    limit: int = Query(default=20, ge=20, le=1000),
) -> list[P.SystemLog]:

    B.required_minimum_role(db, user, C.UserRoles.Admin)

    return await system_log.get_system_logs(db, limit)


@info.get(
    "/system/logfiles",
    summary=f"Get all *.log files from {config.LOG.FILEPATH}",
)
async def read_app_log_files(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.FileListEntry]:

    B.required_minimum_role(db, user, C.UserRoles.Admin)

    return get_log_directory_list(config.LOG.FILEPATH, suffix=".log")


@info.get(
    "/system/xmldumps",
    summary=f"Get all *.xml files from {config.XML_PATH}",
)
async def read_xml_dump_files(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.FileListEntry]:

    B.required_minimum_role(db, user, C.UserRoles.Admin)

    xml_files = get_log_directory_list(config.XML_PATH, suffix=".xml", recursive=True)

    sorted_list = sorted(xml_files, key=lambda f: f.mdatetime, reverse=True)

    return sorted_list


@info.get(
    "/system/logfiles/download",
    summary="Download a specific log file",
)
async def download_log_file(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    filename: str = Query(..., description="Log filename (e.g. app.log)"),
) -> FileResponse:

    B.required_minimum_role(db, user, C.UserRoles.Admin)

    log_dir = Path(config.LOG.FILEPATH).resolve()
    requested = (log_dir / filename).resolve()

    # Path traversal guard
    if requested.parent != log_dir:
        raise HTTPException(status_code=400, detail="Invalid filename")

    if not requested.suffix == ".log":
        raise HTTPException(status_code=400, detail="Only .log files allowed")

    if not requested.is_file():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(requested, media_type="text/plain", filename=filename)


@info.get(
    "/system/xmldumps/download",
    summary="Download a specific xml dump file",
)
async def download_xmldump_file(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    filename: str = Query(..., description="XML filename (e.g. xxx.xml)"),
) -> FileResponse:

    B.required_minimum_role(db, user, C.UserRoles.Admin)

    xml_dir = Path(config.XML_PATH).resolve()
    requested = (xml_dir / filename).resolve()

    # Path traversal guard, dumps are in XML_PATH/<serial>/
    if not requested.is_relative_to(xml_dir):
        raise HTTPException(status_code=400, detail="Invalid filename")

    if not requested.suffix == ".xml":
        raise HTTPException(status_code=400, detail="Only .xml files allowed")

    if not requested.is_file():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(requested, media_type="text/plain", filename=requested.name)
