from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import database_models as D
from ..models import pydantic_models as P


async def add_log(
    db: AsyncSession,
    message: str,
    data: dict[Any, Any] | None = None,
) -> D.PnpLog:
    if data is None:
        data = {}

    log_entry = D.PnpLog(
        message=message,
        data=data,
    )

    db.add(log_entry)
    await db.commit()

    return log_entry


async def get_pnp_logs(db: AsyncSession, limit: int = 20) -> list[P.PnpLog]:
    query = (
        select(D.PnpLog)
        .order_by(D.PnpLog.timestamp.desc(), D.PnpLog.id.desc())
        .limit(limit)
    )
    result = await db.execute(query)
    log_list = result.scalars().all()

    return [P.PnpLog.model_validate(log_entry) for log_entry in log_list]
