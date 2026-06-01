from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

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
        # secure=True,
        max_age=72 * 3600,
    )

    logger.info(MSG.USER.LOGGED_IN.format(username=login_user.preferred_username))

    return token[0]
