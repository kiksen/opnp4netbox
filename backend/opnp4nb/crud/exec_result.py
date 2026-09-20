from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import database_models as D
from ..models import pnp_models as Pnp
from ..models import pydantic_models as P


async def get_exec_results(
    db: AsyncSession, device_id: int, n: int = 10
) -> list[P.ExecResult]:
    query = (
        select(D.ExecResult)
        .where(D.ExecResult.device_id == device_id)
        .order_by(D.ExecResult.timestamp.desc(), D.ExecResult.id.desc())
        .limit(n)
    )
    result = await db.execute(query)
    exec_list = result.scalars().all()

    return [P.ExecResult.model_validate(entry) for entry in exec_list]


async def add_exec_result(
    db: AsyncSession, device: D.Device, response: Pnp.PnpExecResponse
) -> None:
    """
    Add new line to the result table which was received from a cisco device
    """
    db_result = D.ExecResult(
        device_id=device.id,
        exec_send=response.exec_send,
        received_text=response.received_text,
    )

    db.add(db_result)
    await db.commit()
