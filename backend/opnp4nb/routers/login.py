from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from ..crud import user as U
from ..database import get_db
from ..helper.logging_config import logger
from ..models import pydantic_models as P

login = APIRouter(prefix="/login")


@login.put(
    "/", summary="Login local user", description="User needs to exist in database."
)
def put_login_local_user(
    db: Annotated[Session, Depends(get_db)],
    request: Request,
    login_user: P.LoginUser,
) -> P.LoginToken:

    login_token = U.login_user(db, login_user)

    logger.info(f"{login_user.preferred_username} logged in!")

    return login_token
