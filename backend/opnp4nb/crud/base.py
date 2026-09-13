import enum
from uuid import UUID

# import enum
# import uuid
from rich import print as print
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

# from ..config import config
from .. import constants as C
from ..exceptions import NotFoundError, PermissionDeniedError
from ..messages import MSG
from ..models import database_models as D


class GetUserType(enum.Enum):
    id = "id"
    oid = "oid"
    preferred_username = "preferred_username"


async def get_site(
    db: AsyncSession, site_slug: str, detailed_message: str = "", verbose: bool = False
) -> D.Site:
    """
    Checks if an entry/device exists in the database!
    Used by authenticate
    """

    query = select(D.Site).where(D.Site.slug == site_slug)
    result = await db.execute(query)
    site = result.scalars().one_or_none()

    if not site:
        raise NotFoundError(
            message=MSG.BASE.SITE_NOT_FOUND.format(slug=site_slug), model="Site"
        )

    if verbose:
        print(MSG.BASE.GET_SITES.format(detail=detailed_message, site=site))

    return site


async def get_user_or_none(
    db: AsyncSession,
    where: str | int | UUID,
    id_type: GetUserType,
) -> D.User | None:
    """
    Checks if an entry/device exists in the database!
    Used by authenticate
    """
    eager_loads = [
        selectinload(D.User.role).selectinload(D.Role.works),
        selectinload(D.User.sites),
    ]

    if id_type == GetUserType.id:
        statement = select(D.User).where(D.User.id == where).options(*eager_loads)
    elif id_type == GetUserType.oid:
        statement = select(D.User).where(D.User.oid == where).options(*eager_loads)
    elif id_type == GetUserType.preferred_username:
        statement = (
            select(D.User)
            .where(func.lower(D.User.preferred_username) == func.lower(where))
            .options(*eager_loads)
        )
    else:
        raise ValueError(MSG.BASE.WRONG_GET_USER_TYPE)

    result = await db.execute(statement)
    user = result.scalars().one_or_none()

    return user


# T = TypeVar("T", int, str)
async def get_userX(
    db: AsyncSession,
    where_value: str | int | UUID,
    id_type: GetUserType,
    detailed_message: str = "",
    verbose: bool = False,
) -> D.User:
    """
    Checks if an entry/device exists in the database!
    Used by authenticate
    """
    user = await get_user_or_none(db, where_value, id_type)

    if not user:
        raise NotFoundError(
            model="User",
            message=MSG.BASE.USER_NOT_FOUND.format(where=where_value),
            detailed_message=f"{detailed_message}/{id_type.name}",
        )

    if verbose:
        print(MSG.BASE.GET_USER.format(detail=detailed_message, user=user))

    return user


async def get_user_byId(
    db: AsyncSession, user_id: int, detailed_message: str = "", verbose: bool = False
) -> D.User:
    """
    Checks if an entry/device exists in the database!
    user_id is the 'id' if the db record
    """
    statement = (
        select(D.User)
        .where(D.User.id == user_id)
        .options(
            selectinload(D.User.role).selectinload(D.Role.works),
            selectinload(D.User.sites),
        )
    )
    result = await db.execute(statement)
    user = result.scalars().one_or_none()

    if not user:
        raise NotFoundError(model="User", message=detailed_message)

    if verbose:
        print(MSG.BASE.GET_USER_BY_ID.format(detail=detailed_message, user=user))

    return user


async def get_device(
    db: AsyncSession, device_id: int, detailed_message: str = "", verbose: bool = False
) -> D.Device:
    """
    Loads a device by using its database id
    """
    statement = (
        select(D.Device)
        .where(D.Device.id == device_id)
        .options(selectinload(D.Device.site))
    )
    result = await db.execute(statement)
    device = result.scalars().one_or_none()

    if not device:
        raise NotFoundError(
            model="Device",
            message=MSG.BASE.DEVICE_NOT_FOUND_BY_ID.format(device_id=device_id),
            detailed_message=detailed_message,
        )

    if verbose:
        print(MSG.BASE.GET_DEVICE.format(detail=detailed_message, device=device))

    return device


async def get_device_byUDI(
    db: AsyncSession, device_udi: str, detailed_message: str = "", verbose: bool = False
) -> D.Device:
    """
    Checks if a device exists in the database!
    """
    query = (
        select(D.Device)
        .where(D.Device.udi == device_udi)
        .options(selectinload(D.Device.site))
    )
    result = await db.execute(query)
    device = result.scalars().one_or_none()

    if not device:
        raise NotFoundError(
            model="Device",
            message=MSG.BASE.DEVICE_NOT_FOUND_BY_UDI.format(udi=device_udi),
            detailed_message=detailed_message,
        )

    if verbose:
        print(MSG.BASE.GET_BY_UDI.format(device=device))
    return device


async def get_work(
    db: AsyncSession, work: C.PnpWork, detailed_message: str = "", verbose: bool = False
) -> D.Work:

    query = select(D.Work).where(D.Work.work == work)
    result = await db.execute(query)
    work_obj = result.scalars().one_or_none()

    if not work_obj:
        raise NotFoundError(
            model="Work",
            message=MSG.BASE.WORK_NOT_FOUND.format(work=work.value),
            detailed_message=detailed_message,
        )

    if verbose:
        print(MSG.BASE.GET_WORK.format(work=work_obj))
    return work_obj


async def get_role(
    db: AsyncSession,
    role: C.UserRoles,
    detailed_message: str = "",
    verbose: bool = False,
) -> D.Role:

    query = (
        select(D.Role).where(D.Role.role == role).options(selectinload(D.Role.works))
    )
    result = await db.execute(query)
    role_obj = result.scalars().one_or_none()

    if not role_obj:
        raise NotFoundError(
            message=MSG.BASE.ROLE_NOT_FOUND.format(role=role.value),
            detailed_message=detailed_message,
            model="Role",
        )

    if verbose:
        print(MSG.BASE.GET_ROLE.format(role=role_obj))
    return role_obj


def require_role(
    db: AsyncSession,
    user: D.User,
    minimum_required_role: C.UserRoles,
    detailed_message: str = "",
    verbose: bool = False,
) -> D.User:
    """
    Input:
    * User object - currenly logged o user
    * required_role: the minimum role required to access this route/url

    Return D.User
    """

    match minimum_required_role:
        case C.UserRoles.Admin:
            posible_roles = [C.UserRoles.Admin]

        case C.UserRoles.NetboxConfig:
            posible_roles = [C.UserRoles.NetboxConfig, C.UserRoles.Admin]

        case C.UserRoles.DefaultConfig:
            posible_roles = [
                C.UserRoles.DefaultConfig,
                C.UserRoles.NetboxConfig,
                C.UserRoles.Admin,
            ]

        case C.UserRoles.Updater:
            posible_roles = [
                C.UserRoles.Updater,
                C.UserRoles.DefaultConfig,
                C.UserRoles.NetboxConfig,
                C.UserRoles.Admin,
            ]
        case C.UserRoles.Reloader:
            posible_roles = [
                C.UserRoles.Reloader,
                C.UserRoles.Updater,
                C.UserRoles.DefaultConfig,
                C.UserRoles.NetboxConfig,
                C.UserRoles.Admin,
            ]
        case _:
            raise ValueError(
                f"unknown minimum_required_role: {minimum_required_role!r}"
            )

    print("------ ", user.role.role)
    if user.role.role not in posible_roles:
        role_str_list = [str(r.value) for r in posible_roles]

        raise PermissionDeniedError(
            MSG.BASE.PERMISSION_DENIED_ROLE.format(
                roles=role_str_list,
                detail=detailed_message,
                user_role=user.role.role.name,
            )
        )

    return user


def require_site_slug(site_slug: str, user: D.User):
    """
    Checks if site_slug is part of the user object.

    It uses a string and not the DB object because the api client sends a string, this
    saves one db lookup.

    Admin will be always ok

    :param site_slug: string
    :param user: db user object (D.User)
    """
    site_list = user.site_list()

    # Admin can do all sites
    if user.role.role == C.UserRoles.Admin:
        return

    # check site
    if site_slug not in site_list:
        raise PermissionDeniedError(
            MSG.BASE.PERMISSION_DENIED_SITE_SLUG.format(site_slug=site_slug)
        )


def require_site(site: D.Site, user: D.User):
    """
    Checks if site is part of the user.sites object.

    It uses a string and not the DB object because the api client sends a string, this
    saves one db lookup.

    Admin will be always ok

    :param site : D.Site
    :param user: D.User
    """
    # Admin can do all sites
    if user.role.role == C.UserRoles.Admin:
        return

    # check site
    if site not in user.sites:
        raise PermissionDeniedError(
            MSG.BASE.PERMISSION_DENIED_SITE.format(site=site.slug)
        )


def require_work(work: D.Work, user: D.User):
    """
    Checks whether the specified work is assigned to the user's role.

    Args:
        work: The work to check.
        user: The user whose role's assigned works are checked.

    Raises:
        PermissionDeniedError: If the work is not assigned to the user's role.
    """
    if work not in user.role.works:
        raise PermissionDeniedError(
            MSG.BASE.PERMISSION_DENIED_WORK.format(
                username=user.preferred_username,
                work=work.description,
                allowed_works=user.role.works,
            )
        )
