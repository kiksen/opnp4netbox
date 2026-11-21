from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..config import config
from ..exceptions import (
    AlreadyExistsError,
    ChangeError,
    NotFoundError,
    PermissionDeniedError,
    WrongValueError,
)
from ..helper.logging_config import logger
from ..helper.password import PasswordHash
from ..helper.print import print as print
from ..messages import MSG
from ..models import database_models as D
from ..models import pydantic_models as P
from ..models.jwt_model import JWTTokenBase
from . import base as B


async def get_all_users(db: AsyncSession, verbose: bool = False) -> list[P.User]:
    """
    This funktion is for administrators to read all users.
    """

    query = select(D.User)
    result = await db.execute(query)
    all_users = result.scalars().all()

    return [P.User.model_validate(user) for user in all_users]


async def get_existing_user_oids(db: AsyncSession) -> set[UUID]:
    """
    All oids of users that already exist in opnp4nb.
    """
    result = await db.execute(select(D.User.oid))
    return set(result.scalars().all())


async def get_me(db: AsyncSession, user_oid: UUID, verbose: bool = False) -> P.User:
    """
    Get loged on user.
    user_oid is usually comming from request.state.token.oid
    """
    user: D.User = await B.get_userX(
        db, user_oid, B.GetUserType.oid, detailed_message="get_me"
    )

    return user.as_pydantic()


async def update_lastseen(
    db: AsyncSession, user: D.User, verbose: bool = False
) -> D.User:
    """
    This function is called by user to update last_seen. It will not check if the user exists!
    """
    user.last_seen = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(user)

    return user


async def create_entra_user(
    db: AsyncSession, new_user: D.User, verbose: bool = False
) -> D.User:
    # prüfen ob oid des Userobjektes existiert
    existing_user = await B.get_user_or_none(
        db,
        new_user.oid,
        B.GetUserType.oid,
    )

    if existing_user:
        return existing_user

    # load no permission role
    role = await B.get_role(
        db,
        C.UserRoles.NoPermission,
        detailed_message="create_or_update_user",
        verbose=verbose,
    )

    new_user.role = role
    new_user.user_type = C.UserType.entra

    # Werte vor dem commit sichern: nach einem rollback ist new_user detached,
    # ein Zugriff auf Relationships (role, lazy="joined") würde lazy-loaden.
    oid = new_user.oid
    username = new_user.preferred_username

    db.add(new_user)

    try:
        await db.commit()

    except IntegrityError:
        # Ein paralleler Request hat den User zwischen unserem Check und dem commit
        # angelegt (jeder Request hat seine eigene Session). Das rollback beendet die
        # Transaktion, erst dadurch sieht das folgende SELECT den fremden commit.
        await db.rollback()

        existing_user = await B.get_user_or_none(db, oid, B.GetUserType.oid)

        if not existing_user:
            # Kollision war nicht die oid, sondern z.B. preferred_username
            raise AlreadyExistsError(MSG.USER.ALREADY_EXISTS.format(username=username))

        logger.info(MSG.USER.ENTRA_RACE_RESOLVED.format(username=username))
        return existing_user

    await db.refresh(new_user)

    if verbose:
        print(MSG.USER.CREATED_NO_PERMISSIONS.format(user=new_user))

    return new_user


async def create_local_user(db: AsyncSession, new_user: P.NewUser) -> D.User:
    """
    This function is called if a new user is created via web-ui by an admin.
    It will check preferred_username to be uniqe.
    """
    existing_user = await B.get_user_or_none(
        db,
        new_user.preferred_username,
        B.GetUserType.preferred_username,
    )

    if existing_user:
        raise AlreadyExistsError(
            MSG.USER.ALREADY_EXISTS.format(username=new_user.preferred_username)
        )

    password_hash = PasswordHash.hash_password(new_user.password_clear)

    role_db = await B.get_role(
        db, new_user.role, detailed_message="get_role in create_user"
    )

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
        site: D.Site = await B.get_site(db, site_slug, detailed_message="create_user")
        user.sites.append(site)

    await db.commit()
    await db.refresh(user)
    return user


async def reset_user_password(
    db: AsyncSession, id: int, reset_password: P.ResetPassword
) -> D.User:
    """
    This function is called if a new user is created via web-ui by an admin.
    It will check preferred_username to be uniqe.
    """
    existing_user = await B.get_user_byId(db, id)

    if not existing_user:
        raise NotFoundError(
            MSG.USER.NOT_FOUND.format(usernmae=existing_user.preferred_username)
        )

    if existing_user.user_type is not C.UserType.local:
        raise WrongValueError(
            message=MSG.USER.NOT_LOCAL.format(
                username={existing_user.preferred_username}
            )
        )

    existing_user.password_hash = PasswordHash.hash_password(
        reset_password.password_clear
    )

    await db.commit()
    return existing_user


async def login_user(
    db: AsyncSession, client_user: P.LoginUser
) -> tuple[P.LoginToken, str]:
    """
    Login user - only used for user type local. never for entra
    Returns the access token as P.LoginToken and the refresh token as string
    """

    try:
        user: D.User = await B.get_userX(
            db, client_user.preferred_username, B.GetUserType.preferred_username
        )
    except NotFoundError:
        # switch user not found error to general login failed error
        print("HIER HIER")
        raise PermissionDeniedError(MSG.USER.LOGIN_FAILED)

    logged_in = PasswordHash.verify_password(
        client_user.password_clear, user.password_hash
    )

    if not logged_in:
        raise PermissionDeniedError(MSG.USER.LOGIN_FAILED)

    access_token = _encode_local_token(
        user, config.LOCAL_TOKEN.AUDIENCE, timedelta(hours=8)
    )
    refresh_token = _encode_local_token(
        user, config.LOCAL_TOKEN.AUDIENCE_REFRESH, timedelta(hours=24 * 3)
    )

    return P.LoginToken(token=access_token), refresh_token


def _encode_local_token(user: D.User, audience: str, lifetime: timedelta) -> str:
    """
    Signs a local token for the user. The audience separates access and refresh tokens.
    """
    token_model = JWTTokenBase(
        aud=audience,
        iss=config.LOCAL_TOKEN.ISS_LOCAL,
        exp=int((datetime.now() + lifetime).timestamp()),
        preferred_username=user.preferred_username,
        name=user.name,
        oid=user.oid,
    )

    # pydantic to dict (mode="json" -> UUID/datetime become JSON serializable)
    return jwt.encode(
        token_model.model_dump(mode="json"),
        config.LOCAL_TOKEN.SECRET,
        algorithm=config.LOCAL_TOKEN.ALG,
    )


async def refresh_local_token(
    db: AsyncSession, refresh_token: str | None
) -> P.LoginToken:
    """
    Issues a new access token for a valid local refresh token.
    The refresh token is only accepted with the refresh audience and for an existing local user.
    """
    if not refresh_token:
        raise PermissionDeniedError(MSG.AUTH.REFRESH_FAILED)

    try:
        decoded = jwt.decode(
            refresh_token,
            config.LOCAL_TOKEN.SECRET,
            algorithms=[config.LOCAL_TOKEN.ALG],
            audience=config.LOCAL_TOKEN.AUDIENCE_REFRESH,
            issuer=config.LOCAL_TOKEN.ISS_LOCAL,
            options={"require": ["exp", "aud", "iss"]},
        )
        token = JWTTokenBase(**decoded)
    except (jwt.PyJWTError, ValidationError) as e:
        logger.warning("Refresh token verification failed %s", e)
        raise PermissionDeniedError(MSG.AUTH.REFRESH_FAILED)

    user = await B.get_user_or_none(db, token.oid, B.GetUserType.oid)
    if not user or user.user_type != C.UserType.local:
        raise PermissionDeniedError(MSG.AUTH.REFRESH_FAILED)

    return P.LoginToken(
        token=_encode_local_token(user, config.LOCAL_TOKEN.AUDIENCE, timedelta(hours=8))
    )


async def assign_user_to_site(
    db: AsyncSession, user_id: int, site_slug: str, verbose: bool = False
) -> P.DetailReturn:
    """
    Assings a user to a site based on user_oid string
    """
    user: D.User = await B.get_userX(
        db,
        user_id,
        B.GetUserType.id,
        detailed_message="assign_user_to_site",
    )

    site: D.Site = await B.get_site(
        db, site_slug, detailed_message="assign_user_to_site", verbose=verbose
    )

    if site not in user.sites:
        user.sites.append(site)
        await db.commit()
        if verbose:
            print(
                MSG.USER.SITE_ADDED.format(
                    site=site.name, username=user.preferred_username
                )
            )
    else:
        if verbose:
            print(MSG.USER.SITE_ALREADY_IN.format(site=site.name))
        raise ChangeError(
            model="User",
            message=MSG.USER.SITE_ALREADY_ATTACHED.format(
                site=site.name, username=user.preferred_username
            ),
        )

    # user.sites.append()
    return P.return_message(
        f"Success assigned '{site_slug}' to {user.preferred_username}",
        result=user.as_dict(),
    )


async def remove_site_from_user(
    db: AsyncSession, user_id: int, site_slug: str, verbose: bool = False
) -> P.DetailReturn:
    """
    Assings a user to a site based on user_oid string
    """
    user: D.User = await B.get_userX(
        db,
        user_id,
        B.GetUserType.id,
        detailed_message="remove_site_from_user",
    )

    site: D.Site = await B.get_site(
        db, site_slug, detailed_message="remove_site_from_user", verbose=verbose
    )

    if site in user.sites:
        user.sites.remove(site)
        await db.commit()
        if verbose:
            print(
                MSG.USER.SITE_REMOVED.format(
                    site=site.name, username=user.preferred_username
                )
            )

    else:
        if verbose:
            print(MSG.USER.SITE_NOT_ATTACHED_PRINT.format(site=site.name))
        raise ChangeError(
            message=MSG.USER.SITE_WAS_NOT_ATTACHED.format(
                site=site.name, username=user.preferred_username
            ),
            model="User",
        )

    return P.return_message(
        f"Success removed '{site_slug}' removed from {user.preferred_username}",
        result=user.as_dict(),
    )


async def set_user_role(
    db: AsyncSession, user_to_change: D.User, new_role: C.UserRoles
) -> P.User:
    """
    Sets a user role based on a preloaded user database object.5
    """

    role = await B.get_role(db, new_role, detailed_message="set_user_role")
    user_to_change.role = role
    await db.commit()

    return P.User.model_validate(user_to_change)


async def set_user_role_safe(
    db: AsyncSession, user_to_change: D.User, me: D.User, new_role: C.UserRoles
) -> P.DetailReturn:
    """
    Sets a user role based on a preloaded user database object.5
    """

    # when role is the same, do nothing
    if user_to_change.role.role != new_role:
        # don't allow to change yourself!
        if user_to_change.id == me.id:
            raise ChangeError(MSG.USER.CANNOT_CHANGE_SELF)

        role = await B.get_role(db, new_role, detailed_message="set_user_role")
        user_to_change.role = role
        await db.commit()

    return P.return_message(result=user_to_change.as_dict())


async def delete_user(
    db: AsyncSession, me: D.User, delete_user: D.User, verbose: bool = False
) -> P.DetailReturn:
    """
    Deletes a user based on oid_strings.
    It checks if you try to delete yourself.
    """

    if me.id == delete_user.id:
        raise ChangeError(MSG.USER.CANNOT_DELETE_SELF)

    await db.delete(delete_user)
    await db.commit()

    return P.return_message(result=delete_user.as_dict())
