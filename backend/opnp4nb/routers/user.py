from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..crud import base as B
from ..crud import system_log as system_log
from ..crud import user as U
from ..dependencies import get_db
from ..exceptions import AlreadyExistsError
from ..helper import entra_graph
from ..messages import MSG
from ..models import database_models as D
from ..models import pydantic_models as P

user = APIRouter(prefix="/user")


@user.get("", response_model=list[P.User])
async def read_all_users(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.User]:
    user = B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="get_all_users",
    )

    liste = await U.get_all_users(db, verbose=True)

    return liste


@user.get("/me")
async def get_me(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> P.User:

    me = await U.get_me(db, user.oid, verbose=True)

    return me


@user.post("")
async def create_user(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    new_user: P.NewUser,
) -> P.DetailReturn:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="create_user /create",
        verbose=False,
    )

    db_new_user = await U.create_local_user(db, new_user)

    await system_log.add_user_log(
        db,
        user,
        f"created local user {db_new_user.preferred_username}",
        data=db_new_user.as_dict(),
    )

    return P.return_message(f"User {db_new_user.preferred_username} created!")


@user.get("/entra/groups")
async def read_entra_groups(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.EntraGroup]:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="read_entra_groups",
    )

    return await entra_graph.list_entra_groups()


@user.get("/entra/users")
async def read_entra_users(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    group: str | None = None,
) -> list[P.EntraUser]:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="read_entra_users",
    )

    # load all user oids from database
    existing_oids = await U.get_existing_user_oids(db)

    return await entra_graph.list_entra_users(existing_oids, group)


@user.post("/entra/{oid}")
async def create_entra_user(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    oid: UUID,
) -> P.DetailReturn:
    """
    Add an Entra user with the role NoPermission. Name and username come from Graph,
    not from the client, and the user must be in one of the groups of ENTRA__GROUPS.
    """

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="create_entra_user",
    )

    # checks if the users exists in one of the configured groups
    entra_user = await entra_graph.get_entra_user(oid)

    if await B.get_user_or_none(db, oid, B.GetUserType.oid):
        raise AlreadyExistsError(
            MSG.USER.ALREADY_EXISTS.format(username=entra_user.preferred_username)
        )

    db_new_user = await U.create_entra_user(
        db,
        D.User(
            oid=entra_user.oid,
            name=entra_user.name,
            preferred_username=entra_user.preferred_username,
            user_type=C.UserType.entra,
        ),
    )

    await system_log.add_user_log(
        db,
        user,
        f"added entra user {db_new_user.preferred_username}",
        data=db_new_user.as_dict(),
    )

    return P.return_message(f"User {db_new_user.preferred_username} added!")


@user.get("/{id}")
async def read_user_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> P.User:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message=f"read_user_id /user/{id}",
    )

    return_user: D.User = await B.get_userX(
        db, id, B.GetUserType.id, detailed_message=f"read_user_id /user/{id}"
    )

    return P.User.model_validate(return_user)


@user.delete("/{id}")
async def remove_user(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
) -> P.DetailReturn:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="delete a user",
    )

    delete_user = await B.get_userX(
        db, id, B.GetUserType.id, detailed_message=f"User id {id} not found!"
    )

    message = await U.delete_user(db, user, delete_user, verbose=False)

    await system_log.add_user_log(
        db,
        user,
        f"{delete_user.preferred_username} was deleted!",
        data=message.model_dump(),
    )
    return message


@user.delete("/{id}/site/{site_slug}")
async def delete_user_site(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
    site_slug: str,
) -> P.DetailReturn:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="delete_user_site",
        verbose=False,
    )

    result = await U.remove_site_from_user(db, id, site_slug)

    changed_user = await B.get_userX(db, id, B.GetUserType.id)

    await system_log.add_user_log(
        db,
        user,
        f"{changed_user.preferred_username} was removed from {site_slug}",
        data=result.model_dump(),
    )

    return result


@user.patch("/{id}/role/{role}")
async def put_user_role(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
    role: C.UserRoles,
) -> P.DetailReturn:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="put_user_role",
        verbose=False,
    )

    user_to_change = await B.get_userX(db, id, B.GetUserType.id)

    last_role = user_to_change.role.role.value

    result = await U.set_user_role_safe(db, user_to_change, user, role)

    await system_log.add_user_log(
        db,
        user,
        f"{user_to_change.preferred_username} role was changed from '{last_role}' to '{role.value}'",
        data=result.model_dump(),
    )

    return result


@user.patch("/{id}/site/{site_slug}")
async def patch_user_site(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
    site_slug: str,
) -> P.DetailReturn:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="patch_user_site",
        verbose=False,
    )

    result = await U.assign_user_to_site(db, id, site_slug)

    changed_user = await B.get_userX(db, id, B.GetUserType.id)

    await system_log.add_user_log(
        db,
        user,
        f"{changed_user.preferred_username} was added to {site_slug}",
        data=result.model_dump(),
    )

    return result


@user.patch("/{id}/password")
async def resetpassword(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    id: int,
    reset_password: P.ResetPassword,
) -> P.DetailReturn:

    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="resetpassword",
        verbose=False,
    )

    changed_user = await U.reset_user_password(db, id, reset_password)

    await system_log.add_user_log(
        db,
        user,
        MSG.USER.PASSWORD_CHANGED.format(username=changed_user.preferred_username),
    )
    return P.return_message(
        message=MSG.USER.PASSWORD_CHANGED.format(
            username=changed_user.preferred_username
        )
    )
