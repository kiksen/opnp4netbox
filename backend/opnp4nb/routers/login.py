from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import config
from ..crud import user as U
from ..dependencies import get_db
from ..exceptions import PermissionDeniedError
from ..helper.logging_config import logger
from ..messages import MSG
from ..models import pydantic_models as P

login = APIRouter(prefix="/login")


@login.put(
    "", summary="Login local user", description="User needs to exist in database."
)
async def put_login_local_user(
    db: Annotated[AsyncSession, Depends(get_db)],
    login_user: P.LoginUser,
) -> P.LoginToken:

    # the flag also closes the API, not only the login form in the frontend
    if not config.LOCAL_LOGIN:
        raise PermissionDeniedError(MSG.AUTH.LOCAL_LOGIN_DISABLED)

    token = await U.login_user(db, login_user)

    logger.info(MSG.USER.LOGGED_IN.format(username=login_user.preferred_username))

    return token
