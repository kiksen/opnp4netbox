from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..authenticate import authenticate_user
from ..crud import base as B
from ..crud import device as dev
from ..crud import site as S
from ..dependencies import get_db, get_inventory_adapter
from ..models import database_models as D
from ..models import pydantic_models as P
from ..ports.inventory_port import InventoryPort

site = APIRouter(prefix="/site")


# request: Request,
@site.get("", response_model=list[P.Site])
async def read_sites(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.Site]:

    # all Roles are allowd to get their sites

    return await S.get_sites_for_user(db, user.oid)


@site.put("/sync", summary="Sync sites from database with netbox instance.")
async def sync_sites_netbox(
    db: Annotated[AsyncSession, Depends(get_db)],
    nb: Annotated[InventoryPort, Depends(get_inventory_adapter)],
    user: Annotated[D.User, Depends(authenticate_user)],
) -> list[P.Site]:

    B.required_minimum_role(
        db, user, C.UserRoles.Admin, detailed_message="sync sites with netbox"
    )

    nb_site_list = await nb.get_sites()
    await S.sync_sites_with_netbox(db, nb_site_list)

    return await S.get_sites_all(db)


@site.get(
    "/{site_slug}/devices",
    summary="Get all devices for a site",
    description="Admin will get all devices, a user will get only devices if the site is assigned to their profile.",
)
async def read_devices_for_site(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    site_slug: str,
) -> list[P.Device]:
    B.require_site_slug(site_slug, user)
    return await dev.get_devices_for_siteSlug(db, site_slug)


@site.get(
    "/{site_slug}/stats",
    summary="Get the device counts for a site",
    description="Admin can read every site, a user only a site assigned to their profile.",
)
async def read_device_stats_for_site(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[D.User, Depends(authenticate_user)],
    site_slug: str,
    minutes: Annotated[int, Query(ge=1, le=1440)] = 5,
) -> P.DeviceStats:
    B.require_site_slug(site_slug, user)
    site_obj = await B.get_site(db, site_slug, detailed_message="get_site_stats")
    return await dev.get_device_stats(db, minutes, site_obj)
