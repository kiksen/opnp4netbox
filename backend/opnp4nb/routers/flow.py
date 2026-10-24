from typing import Annotated

from fastapi import APIRouter, Depends

from .. import constants as C
from ..authenticate import authenticate_user
from ..crud import base as B
from ..models import database_models as D
from ..models.flow_models import FlowInfo

flows = APIRouter(prefix="/flows")


@flows.get(
    "",
    summary="Flows the current user may start",
    description="Sorted by menu group and order. System-only flows are never listed.",
)
async def get_flows(
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[FlowInfo]:
    allowed = [
        (name, flow)
        for name, flow in C.FLOWS.items()
        if B.user_may_start_flow(name, user)
    ]
    # group order = order of the FlowGroup members
    groups = list(C.FlowGroup)
    allowed.sort(key=lambda item: (groups.index(item[1].group), item[1].order))

    return [
        FlowInfo(
            name=name,
            label=flow.label,
            description=flow.description,
            group=flow.group,
            steps=list(flow.steps),
            needs_netbox=any(w not in C.PnpWorkWithoutNetbox for w in flow.steps),
        )
        for name, flow in allowed
    ]
