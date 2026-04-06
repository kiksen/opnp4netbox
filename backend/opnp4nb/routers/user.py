from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import constants as C
from ..authenticate import authenticate_user
from ..crud import base as B
from ..crud import system_log as system_log
from ..crud import user as U
from ..database import get_db
from ..models import database_models as D
from ..models import pydantic_models as P

user = APIRouter(prefix="/user")


# get all users
@user.get("/", response_model=list[P.User])
def read_all_users(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.User]:
    user = B.require_role(
        db,
        user,
        required_roles=C.UserRoles.Admin,
        detailed_message="get_all_users",
    )

    liste = U.get_all_users(db, verbose=True)

    return liste


@user.get("/me")
def get_me(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> P.User:

    me = U.get_me(db, user.oid, verbose=True)

    return me


@user.get("/id/{id}")
def read_user_id(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> P.User:

    B.require_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message=f"read_user_id /user/{id}",
    )

    return_user: D.User = B.get_userX(
        db, id, B.GetUserType.id, detailed_message=f"read_user_id /user/{id}"
    )

    return P.User.model_validate(return_user)


@user.post("/")
def create_user(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    new_user: P.NewUser,
) -> P.DetailReturn:

    B.require_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="create_user /create",
        verbose=False,
    )

    db_new_user = U.create_local_user(db, new_user)

    system_log.add_user_log(
        db,
        user,
        f"created local user {db_new_user.preferred_username}",
        data=db_new_user.as_dict(),
    )

    return P.return_message(f"User {db_new_user.preferred_username} created!")


@user.delete("/id/{id}")
def remove_user(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> P.DetailReturn:

    B.require_role(
        db,
        user,
        required_roles=C.UserRoles.Admin,
        detailed_message="delete a user",
    )

    # delete_user = B.get_user_byId(db, id, detailed_message=f"User id {id} not found!")
    delete_user = B.get_userX(
        db, id, B.GetUserType.id, detailed_message=f"User id {id} not found!"
    )

    message = U.delete_user(db, user, delete_user, verbose=False)

    system_log.add_user_log(
        db,
        user,
        f"{delete_user.preferred_username} was deleted!",
        data=message.model_dump(),
    )
    return message


@user.delete("/id/{id}/site/{site_slug}")
def delete_user_site(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
    site_slug: str,
) -> P.DetailReturn:

    B.require_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="put_user_site /site/id/site_slug",
        verbose=False,
    )

    result = U.remove_site_from_user(db, id, site_slug)

    # changed_user = B.get_user_byId(db, id)
    changed_user = B.get_userX(db, id, B.GetUserType.id)

    system_log.add_user_log(
        db,
        user,
        f"{changed_user.preferred_username} was removed from {site_slug}",
        data=result.model_dump(),
    )

    return result


@user.put("/id/{id}/role/{role}")
def put_user_role(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
    role: C.UserRoles,
) -> P.DetailReturn:

    B.require_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="put_user_role /role/id/role",
        verbose=False,
    )

    # user_to_change = B.get_user_byId(db, id)
    user_to_change = B.get_userX(db, id, B.GetUserType.id)

    # last role - just for logging, beacuse the db object changes automatically
    last_role = user_to_change.role.role.value

    result = U.set_user_role_safe(db, user_to_change, user, role)

    system_log.add_user_log(
        db,
        user,
        f"{user_to_change.preferred_username} role was changed from '{last_role}' to '{role.value}'",
        data=result.model_dump(),
    )

    return result


@user.put("/id/{id}/site/{site_slug}")
def put_user_site(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
    site_slug: str,
) -> P.DetailReturn:

    B.require_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="put_user_site /site/id/site_slug",
        verbose=False,
    )

    result = U.assign_user_to_site(db, id, site_slug)

    # changed_user = B.get_user_byId(db, id)
    changed_user = B.get_userX(db, id, B.GetUserType.id)

    system_log.add_user_log(
        db,
        user,
        f"{changed_user.preferred_username} was added to {site_slug}",
        data=result.model_dump(),
    )

    return result


@user.get(
    "/roles/",
    summary="Returns a list of all user roles",
    description="Is used to return all available roles to a client.",
)
def get_user_roles(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[C.UserRoles]:

    B.require_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="/user/roles",
        verbose=False,
    )

    return list(C.UserRoles)
