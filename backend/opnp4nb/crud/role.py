from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.database_models import Role


async def create_or_update_role(
    session: AsyncSession, role: Role, verbose: bool = False
) -> Role:

    query = select(Role).where(Role.role == role.role)
    result = await session.execute(query)
    exists = result.scalars().one_or_none()

    if not exists:
        session.add(role)
        await session.commit()
        if verbose:
            print(f"Role created: {role.description}")
        return role

    if verbose:
        print(f"Role exists: {role.description}")

    return exists
