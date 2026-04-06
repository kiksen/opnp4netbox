from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import constants as C
from ..models.database_models import Role, Work


def create_or_update_work(session: Session, work: Work, verbose: bool = False) -> Work:

    query = select(Work).where(Work.work == work.work)
    exists = session.scalars(query).one_or_none()

    if not exists:
        session.add(work)
        session.commit()
        if verbose:
            print(f"Work created: {work.description}")

        return work

    if verbose:
        print(f"Work exists {work.description}")

    return exists


def create_or_update_role(session: Session, role: Role, verbose: bool = False) -> Role:

    query = select(Role).where(Role.role == role.role)
    exists = session.scalars(query).one_or_none()

    if not exists:
        session.add(role)
        session.commit()
        if verbose:
            print(f"Role created: {role.description}")
        return role

    if verbose:
        print(f"Role exists: {role.description}")

    return exists


def attach_work_to_role(
    session: Session,
    role_enum: C.UserRoles | Role,
    work_enum: Work | C.PnpWork,
    verbose: bool = False,
):
    if verbose:
        print("Attach work to role")
    # Convert type Role in Enum
    if isinstance(role_enum, Role):
        role_enum = role_enum.role

    # Convert type Work in Enum
    if isinstance(work_enum, Work):
        work_enum = work_enum.work

    query_role = select(Role).where(Role.role == role_enum)
    role = session.scalars(query_role).one_or_none()

    query_work = select(Work).where(Work.work == work_enum)
    work = session.scalars(query_work).one_or_none()

    if work not in role.works:
        role.works.append(work)
        session.commit()
        if verbose:
            print(f"Work {work.description} was attached to {role.description}")
    else:
        if verbose:
            print(f"Work {work.description} is already attached to {role.description}")


def detach_work_from_role(
    session: Session,
    role_enum: C.UserRoles | Role,
    work_enum: C.PnpWork | Work,
    verbose: bool = False,
):
    # Convert type Role in Enum
    if isinstance(role_enum, Role):
        role_enum = role_enum.role

    # Convert type Work in Enum
    if isinstance(work_enum, Work):
        work_enum = work_enum.work

    query_role = select(Role).where(Role.role == role_enum)
    role = session.scalars(query_role).one_or_none()

    query_work = select(Work).where(Work.work == work_enum)
    work = session.scalars(query_work).one_or_none()

    if work in role.works:
        role.works.remove(work)
        session.commit()
        if verbose:
            print(f"Work {work.description} was removed from {role.description}")
    else:
        if verbose:
            print(f"Work {work.description} is NOT attached to {role.description}")
