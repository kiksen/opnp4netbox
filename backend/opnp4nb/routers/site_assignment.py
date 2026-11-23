from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..config import config
from ..crud import base as B
from ..dependencies import get_db, get_inventory_adapter
from ..models import database_models as D
from ..models import pydantic_models as P
from ..pnp.ip_filter import IpFilter
from ..ports.inventory_port import InventoryPort

site_assignment = APIRouter(prefix="/site-assignment")


@site_assignment.get("", response_model=P.SiteAssignment)
async def read_site_assignment(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    nb: Annotated[InventoryPort, Depends(get_inventory_adapter)],
) -> P.SiteAssignment:
    """
    The prefixes matched by NETBOX__SITE_PREFIX_FILTER, read from netbox on every call,
    to check which of them have a site scope. An empty filter matches every prefix,
    then only the number is returned.
    """
    B.required_minimum_role(
        db,
        user,
        C.UserRoles.Admin,
        detailed_message="read the site assignment",
    )

    site_filter = config.NETBOX.SITE_PREFIX_FILTER
    ip_filter = IpFilter()
    await ip_filter.load(nb, [site_filter])
    networks = [e.to_model() for e in ip_filter.include]
    return P.SiteAssignment(
        loaded_at=ip_filter.loaded_at,
        filter=site_filter,
        total=len(networks),
        networks=networks if site_filter else [],
        default_site=config.NETBOX.DEFAULT_SITE_SLUG or None,
        errors=ip_filter.errors,
    )
