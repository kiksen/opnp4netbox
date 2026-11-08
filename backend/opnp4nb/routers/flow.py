from typing import Annotated

from fastapi import APIRouter, Depends

from ..authenticate import authenticate_user
from ..crud import base as B
from ..models import database_models as D
from ..models import flow_models as FM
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
        for name, flow in FM.FLOWS.items()
        if B.user_may_start_flow(name, user)
    ]
    # group order = order of the FlowGroup members
    groups = list(FM.FlowGroup)
    allowed.sort(key=lambda item: (groups.index(item[1].group), item[1].order))

    return [
        FlowInfo(
            name=name,
            label=flow.label,
            description=flow.description,
            group=flow.group,
            steps=list(flow.steps),
            needs_netbox=flow.needs_netbox,
            needs_stack=flow.needs_stack,
        )
        for name, flow in allowed
    ]
