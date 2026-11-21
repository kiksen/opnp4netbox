from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..config import config
from ..crud import user as U
from ..dependencies import get_db
from ..helper.logging_config import logger
from ..messages import MSG
from ..models import pydantic_models as P

login = APIRouter(prefix="/login")


@login.put(
    "", summary="Login local user", description="User needs to exist in database."
)
async def put_login_local_user(
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
    login_user: P.LoginUser,
) -> P.LoginToken:

    token = await U.login_user(db, login_user)

    response.set_cookie(
        key="refresh_token",
        value=token[1],
        httponly=True,
        samesite="strict",
        secure=config.LOCAL_TOKEN.COOKIE_SECURE,
        # the browser only sends the cookie to the refresh endpoint
        path=C.REFRESH_PATH,
        max_age=72 * 3600,
    )

    logger.info(MSG.USER.LOGGED_IN.format(username=login_user.preferred_username))

    return token[0]


@login.put(
    "/refresh",
    summary="Refresh access token",
    description="Uses the refresh token cookie of the local login.",
)
async def put_refresh_local_token(
    db: Annotated[AsyncSession, Depends(get_db)],
    refresh_token: Annotated[str | None, Cookie()] = None,
) -> P.LoginToken:
    return await U.refresh_local_token(db, refresh_token)
