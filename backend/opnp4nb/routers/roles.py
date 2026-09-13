from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..crud import base as B
from ..dependencies import get_db
from ..models import database_models as D

roles = APIRouter(prefix="/roles")


@roles.get(
    "",
    summary="Returns a list of all user roles",
    description="Is used to return all available roles to a client.",
)
async def get_user_roles(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[C.UserRoles]:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="/roles",
        verbose=False,
    )

    return list(C.UserRoles)
