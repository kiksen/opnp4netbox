from datetime import datetime, timedelta

import jwt
from rich import print as print
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import constants as C
from ..config import config
from ..exceptions import AlreadyExistsError, ChangeError, PermissionDeniedError
from ..helper.password import PasswordHash
from ..models import database_models as D
from ..models import pydantic_models as P
from . import base as B


def get_all_users(db: Session, verbose: bool = False) -> list[P.User]:
    """
    This funktion is for administrators to read all users.
    """

    query = select(D.User)
    all_users = db.scalars(query).all()

    return [P.User.model_validate(user) for user in all_users]


def get_me(db: Session, user_oid: str, verbose: bool = False) -> P.User:
    """
    Get loged on user.
    user_oid is usually comming from request.state.token.oid
    """
    user: D.User = B.get_userX(
        db, user_oid, B.GetUserType.oid, detailed_message="get_me"
    )

    # print("Pydantic: ", user.as_pydantic())
    # print("dict new: ", user.as_dict())
    # print("dict old: ", user.as_dict_old())

    return user.as_pydantic()


def update_lastseen(db: Session, user: D.User, verbose: bool = False) -> D.User:
    """
    This function is called by user to update last_seen. It will not check if the user exists!
    """
    # laden nötig?
    user.last_seen = datetime.now()
    db.commit()
    db.refresh(user)

    return user


def create_entra_user(db: Session, new_user: D.User, verbose: bool = False) -> D.User:
    # prüfen ob oid des Userobjektes existiert
    existing_user = B.get_user_or_none(
        db,
        new_user.oid,
        B.GetUserType.oid,
    )

    # user doesn't exist
    if not existing_user:
        # load no permission role
        role = B.get_role(
            db,
            C.UserRoles.NoPermission,
            detailed_message="create_or_update_user",
            verbose=verbose,
        )

        new_user.role = role
        new_user.user_type = C.UserType.entra

        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        if verbose:
            print(f"{new_user} created, but with no permissions. Hahaha!")
        return new_user

    return existing_user


def create_local_user(db: Session, new_user: P.NewUser) -> D.User:
    """
    This function is called if a new user is created via web-ui by an admin.
    It will check preferred_username to be uniqe.
    """
    existing_user = B.get_user_or_none(
        db,
        new_user.preferred_username,
        B.GetUserType.preferred_username,
    )

    if existing_user:
        raise AlreadyExistsError(
            f"User '{new_user.preferred_username}' already exists!"
        )

    password_hash = PasswordHash.hash_password(new_user.password_clear)

    role_db = B.get_role(db, new_user.role, detailed_message="get_role in create_user")

    user: D.User = D.User(
        preferred_username=new_user.preferred_username,
        name=new_user.name,
        user_type=C.UserType.local,
        password_hash=password_hash,
        role=role_db,
    )
    db.add(user)

    # iterate through strings of sites:
    for site_slug in new_user.sites:
        site: D.Site = B.get_site(db, site_slug, detailed_message="create_user")
        user.sites.append(site)

    db.commit()
    db.refresh(user)
    return user


def login_user(db: Session, client_user: P.LoginUser) -> P.LoginToken:
    """
    Login user - only used for user type local. never for entra
    """

    user: D.User = B.get_userX(
        db, client_user.preferred_username, B.GetUserType.preferred_username
    )

    logged_in = PasswordHash.verify_password(
        client_user.password_clear, user.password_hash
    )

    if not logged_in:
        raise PermissionDeniedError("Wrong user or password!")

    token_model = P.JWTTokenBase(
        aud="local",
        iss=config.LOCAL_TOKEN.ISS_LOCAL,
        exp=int((datetime.now() + timedelta(hours=8)).timestamp()),
        preferred_username=user.preferred_username,
        name=user.name,
        oid=user.oid,
    )

    token_content = token_model.model_dump()

    encoded_token = jwt.encode(
        token_content, config.LOCAL_TOKEN.SECRET, algorithm=config.LOCAL_TOKEN.ALG
    )

    return P.LoginToken(token=encoded_token)


def assign_user_to_site(
    db: Session, user_id: int, site_slug: str, verbose: bool = False
) -> P.DetailReturn:
    """
    Assings a user to a site based on user_oid string
    """
    user: D.User = B.get_userX(
        db,
        user_id,
        B.GetUserType.id,
        detailed_message="assign_user_to_site",
    )

    site: D.Site = B.get_site(
        db, site_slug, detailed_message="assign_user_to_site", verbose=verbose
    )

    if site not in user.sites:
        user.sites.append(site)
        db.commit()
        if verbose:
            print(f"Added {site.name} to user.sites of {user.preferred_username}")
    else:
        if verbose:
            print(f"{site.name} already in user.sites")
        raise ChangeError(
            model="User",
            message=f"{site.name} was already attached to {user.preferred_username}!",
        )

    # user.sites.append()
    return P.return_message(
        f"Success assigned '{site_slug}' to {user.preferred_username}",
        result=user.as_dict(),
    )


def remove_site_from_user(
    db: Session, user_id: int, site_slug: str, verbose: bool = False
) -> P.DetailReturn:
    """
    Assings a user to a site based on user_oid string
    """
    user: D.User = B.get_userX(
        db,
        user_id,
        B.GetUserType.id,
        detailed_message="remove_site_from_user",
    )

    site: D.Site = B.get_site(
        db, site_slug, detailed_message="remove_site_from_user", verbose=verbose
    )

    if site in user.sites:
        user.sites.remove(site)
        db.commit()
        if verbose:
            print(f"Removed {site.name} from user.sites of {user.preferred_username}")

    else:
        if verbose:
            print(f"{site.name} was not attached to user!")
        raise ChangeError(
            message=f"{site.name} was not attached to {user.preferred_username}!",
            model="User",
        )

    return P.return_message(
        f"Success removed '{site_slug}' removed from {user.preferred_username}",
        result=user.as_dict(),
    )


def set_user_role(db: Session, user_to_change: D.User, new_role: C.UserRoles) -> P.User:
    """
    Sets a user role based on a preloaded user database object.5
    """

    role = B.get_role(db, new_role, detailed_message="set_user_role")
    user_to_change.role = role
    db.commit()

    return P.User.model_validate(user_to_change)


def set_user_role_safe(
    db: Session, user_to_change: D.User, me: D.User, new_role: C.UserRoles
) -> P.DetailReturn:
    """
    Sets a user role based on a preloaded user database object.5
    """

    # when role is the same, do nothing
    if user_to_change.role.role != new_role:
        # don't allow to change yourself!
        if user_to_change.id == me.id:
            raise ChangeError("Sorry, you can't change your own user!")

        role = B.get_role(db, new_role, detailed_message="set_user_role")
        user_to_change.role = role
        db.commit()

    return P.return_message(result=user_to_change.as_dict())


# def get_allowedWorks_for_user(
#     session: Session, oid: str, verbose: bool = False
# ) -> list[P.Work]:
#     """
#     Read all entry from database for a specific site
#     Used by authenticate
#     Returns an empty list if the user is not found!
#     """
#     retList: list[P.Work] = []

#     statement = select(D.User).where(D.User.oid == oid)
#     user = session.scalars(statement).one_or_none()

#     if user is None:
#         return []

#     for work in user.role.works:
#         retList.append(P.Work.model_validate(work))

#     if verbose:
#         print(retList)

#     return retList


def delete_user(
    db: Session, me: D.User, delete_user: D.User, verbose: bool = False
) -> P.DetailReturn:
    """
    Deletes a user based on oid_strings.
    It checks if you try to delete yourself.
    """

    if me.id == delete_user.id:
        raise ChangeError("Sorry, you can't delete yourself!")

    db.delete(delete_user)
    db.commit()

    return P.return_message(result=delete_user.as_dict())
