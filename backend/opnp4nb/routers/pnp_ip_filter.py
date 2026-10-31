from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..config import config
from ..crud import base as B
from ..dependencies import get_db
from ..models import database_models as D
from ..models import pydantic_models as P
from ..pnp.ip_filter import IpFilter

pnp_ip_filter = APIRouter(prefix="/pnp-ip-filter")


@pnp_ip_filter.get("", response_model=P.PnpIpFilter)
async def read_pnp_ip_filter(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> P.PnpIpFilter:
    """
    The include and exclude networks of the /pnp/ ip filter as loaded at startup.
    """
    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="read the pnp ip filter",
    )

    ip_filter: IpFilter = getattr(request.app.state, "ip_filter", None) or IpFilter()
    return ip_filter.to_model(config.PNP_IP_FILTER_ENABLE)
