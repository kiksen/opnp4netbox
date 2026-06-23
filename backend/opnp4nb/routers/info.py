from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..config import config
from ..crud import base as B
from ..crud import pnp_log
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

    user = B.require_role(db, user, required_roles=[C.UserRoles.Admin])

    result = config.model_dump()

    # Remove Tokens
    result["NETBOX"]["TOKEN"] = f"{config.NETBOX.TOKEN[0:3]}*******************"
    result["LOCAL_TOKEN"]["SECRET"] = (
        f"{config.LOCAL_TOKEN.SECRET[0]}*******************"
    )

    # Remove  secrets from URLs
    url = make_url(result["DATABASE_URL"])
    result["DATABASE_URL"] = url.render_as_string(hide_password=True)

    url = make_url(result["IMAGE_SERVER"])
    result["IMAGE_SERVER"] = url.render_as_string(hide_password=True)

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

    B.require_role(db, user, [C.UserRoles.Admin])

    return await system_log.get_system_logs(db, limit)


@info.get(
    "/pnp/logs",
    summary="Get last 20 pnp logs",
)
async def read_last_pnp_logs(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    limit: int = Query(default=20, ge=20, le=1000),
) -> list[P.PnpLog]:

    B.require_role(db, user, [C.UserRoles.Admin])

    return await pnp_log.get_pnp_logs(db, limit)


@info.get(
    "/system/logfiles",
    summary=f"Get all *.log files from {config.LOG.FILEPATH}",
)
async def read_app_log_files(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.FileListEntry]:

    B.require_role(db, user, [C.UserRoles.Admin])

    return get_log_directory_list(config.LOG.FILEPATH)


@info.get(
    "/system/logfiles/download",
    summary="Download a specific log file",
)
async def download_log_file(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    filename: str = Query(..., description="Log filename (e.g. app.log)"),
) -> FileResponse:

    B.require_role(db, user, [C.UserRoles.Admin])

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
