from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from ..crud import user as U
from ..dependencies import get_db
from ..messages import MSG
from ..helper.logging_config import logger
from ..models import pydantic_models as P

login = APIRouter(prefix="/login")


@login.put(
    "/", summary="Login local user", description="User needs to exist in database."
)
async def put_login_local_user(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    login_user: P.LoginUser,
) -> P.LoginToken:

    login_token = await U.login_user(db, login_user)

    logger.info(MSG.USER.LOGGED_IN.format(username=login_user.preferred_username))

    return login_token
