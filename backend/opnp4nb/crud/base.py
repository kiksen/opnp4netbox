import enum

# import enum
# import uuid
from rich import print as print
from sqlalchemy import func, select
from sqlalchemy.orm import Session

# from ..config import config
from .. import constants as C
from ..exceptions import NotFoundError, PermissionDeniedError
from ..models import database_models as D


class GetUserType(enum.Enum):
    id = "id"
    oid = "oid"
    preferred_username = "preferred_username"


def get_site(
    db: Session, site_slug: str, detailed_message: str = "", verbose: bool = False
) -> D.Site:
    """
    Checks if an entry/device exists in the database!
    Used by authenticate
    """

    query = select(D.Site).where(D.Site.slug == site_slug)
    site = db.scalars(query).one_or_none()

    if not site:
        raise NotFoundError(message=f"{site_slug} not found!", model="Site")

    if verbose:
        print(f"get_sites [{detailed_message}]: {site}")

    return site


def get_user_or_none(
    db: Session,
    where_str: str | int,
    id_type: GetUserType,
) -> D.User | None:
    """
    Checks if an entry/device exists in the database!
    Used by authenticate
    """
    if id_type == GetUserType.id:
        statement = select(D.User).where(D.User.id == where_str)
    elif id_type == GetUserType.oid:
        statement = select(D.User).where(D.User.oid == where_str)
    elif id_type == GetUserType.preferred_username:
        statement = select(D.User).where(
            func.lower(D.User.preferred_username) == func.lower(where_str)
        )
    else:
        raise ValueError("Wrong GetUserType")

    user = db.scalars(statement).one_or_none()

    return user


# T = TypeVar("T", int, str)
def get_userX(
    db: Session,
    where_str: str | int,
    id_type: GetUserType,
    detailed_message: str = "",
    verbose: bool = False,
) -> D.User:
    """
    Checks if an entry/device exists in the database!
    Used by authenticate
    """
    user = get_user_or_none(db, where_str, id_type)

    if not user:
        raise NotFoundError(
            model="User",
            message=f"User '{where_str}' not found!",
            detailed_message=f"{detailed_message}/{id_type.name}",
        )

    if verbose:
        print(f"get_user [{detailed_message}]: {user}")

    return user


def get_user_byId(
    db: Session, user_id: int, detailed_message: str = "", verbose: bool = False
) -> D.User:
    """
    Checks if an entry/device exists in the database!
    user_id is the 'id' if the db record
    """
    statement = select(D.User).where(D.User.id == user_id)
    user = db.scalars(statement).one_or_none()

    if not user:
        raise NotFoundError(model="User", message=detailed_message)

    if verbose:
        print(f"get_user_byId [{detailed_message}]: {user}")

    return user


def get_device(
    db: Session, device_id: int, detailed_message: str = "", verbose: bool = False
) -> D.Device:
    """
    Loads a device by using its database id
    """
    statement = select(D.Device).where(D.Device.id == device_id)
    device = db.scalars(statement).one_or_none()

    if not device:
        raise NotFoundError(
            model="Device",
            message=f"Device with ID {device_id} not found!",
            detailed_message=detailed_message,
        )

    if verbose:
        print(f"get_device [{detailed_message}]: {device}")

    return device


def get_device_byUDI(
    db: Session, device_udi: str, detailed_message: str = "", verbose: bool = False
) -> D.Device:
    """
    Checks if a device exists in the database!
    """
    query = select(D.Device).where(D.Device.udi == device_udi)
    device = db.scalars(query).one_or_none()

    if not device:
        raise NotFoundError(
            model="Device",
            message=f"Device {device_udi}",
            detailed_message=detailed_message,
        )

    if verbose:
        print(f"Get by UDI {device}")
    return device


def get_work(
    db: Session, work: C.PnpWork, detailed_message: str = "", verbose: bool = False
) -> D.Work:

    query = select(D.Work).where(D.Work.work == work)
    work_obj = db.scalars(query).one_or_none()

    if not work_obj:
        raise NotFoundError(
            model="Work",
            message=f"Work {work.value} not found",
            detailed_message=detailed_message,
        )

    if verbose:
        print(f"Get work by work {work_obj}")
    return work_obj


def get_role(
    db: Session, role: C.UserRoles, detailed_message: str = "", verbose: bool = False
) -> D.Role:

    query = select(D.Role).where(D.Role.role == role)
    role_obj = db.scalars(query).one_or_none()

    if not role_obj:
        raise NotFoundError(
            message=f"Role {role.value} not found",
            detailed_message=detailed_message,
            model="Role",
        )

    if verbose:
        print(f"Get role {role_obj}")
    return role_obj


def require_role(
    db: Session,
    user: D.User,
    required_roles: C.UserRoles | list[C.UserRoles],
    detailed_message: str = "",
    verbose: bool = False,
) -> D.User:
    """
    Loads the user of user_oid and returns it, but if the user dosn't have required_role
    it will except
    Return D.User
    """

    # make sure required_roles is always a list
    if isinstance(required_roles, C.UserRoles):
        required_roles = [required_roles]

    if user.role.role not in required_roles:
        role_str_list = [str(r.value) for r in required_roles]

        raise PermissionDeniedError(
            f"You need to be one of {role_str_list} to {detailed_message}. You are '{user.role.role.name}'"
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
        raise PermissionDeniedError(f"User not authorized to crud site '{site_slug}'!")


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
        raise PermissionDeniedError(f"User not authorized to crud site '{site.slug}'!")


def require_work(work: D.Work, user: D.User):
    if work not in user.role.works:
        raise PermissionDeniedError(
            f"{user.preferred_username} doesn't have {work.description}. Only {user.role.works}"
        )
