from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import constants as C
from ..authenticate import authenticate_user
from ..crud import base as B
from ..crud import site as S
from ..database import get_db
from ..models import database_models as D
from ..models import pydantic_models as P

site = APIRouter(prefix="/site")


# request: Request,
@site.get("/", response_model=list[P.Site])
def read_sites(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.Site]:

    # all Roles are allowd to get their sites

    return S.get_sites_for_user(db, user.oid)


@site.get("/all")
def read_sites_all(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.Site]:

    B.require_role(db, user, C.UserRoles.Admin, detailed_message="get_all_sites")

    return S.get_sites_all(db)


@site.put("/sync", summary="Sync sites from database with netbox instance.")
def sync_sites_netbox(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.Site]:

    B.require_role(
        db, user, C.UserRoles.Admin, detailed_message="sync sites with netbox"
    )

    S.sync_sites_with_netbox(db)

    return S.get_sites_all(db)
