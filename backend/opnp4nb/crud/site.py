from typing import Any

import httpx
from rich import print as print
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..config import config
from ..messages import MSG
from ..crud import base as B
from ..exceptions import AlreadyExistsError, ServiceError, UnreachbleError
from ..models import database_models as D
from ..models import pydantic_models as P
from ..netbox.netbox_adapter import AsyncNetboxCustom


async def get_sites_for_user(
    db: AsyncSession, user_oid: str, verbose: bool = False
) -> list[P.Site]:
    """
    Read all sites from database for a specific user.
    If the user is Admin, get all sites.
    If the user is something else, just the the assigned sites.
    Return array of dicts (id, slug).
    """

    user: D.User = await B.get_userX(
        db, user_oid, B.GetUserType.oid, detailed_message="get_sites"
    )

    # print(f"{user.role.role}  {C.UserRoles.Admin}")

    if user.role.role == C.UserRoles.Admin:
        # get all sites
        query = select(D.Site)
        result = await db.scalars(query)
        sites = result.all()

        retList = [P.Site.model_validate(site) for site in sites]
    else:
        # all other roles (!admin) get sites from user
        retList = [P.Site.model_validate(site) for site in user.sites]

    if verbose:
        print(retList)

    return retList


async def get_sites_all(db: AsyncSession, verbose: bool = False) -> list[P.Site]:
    """
    Read all sites from database
    """

    # get all sites
    query = select(D.Site)

    result = await db.scalars(query)
    sites = result.all()

    retList = [P.Site.model_validate(site) for site in sites]

    if verbose:
        print(retList)

    return retList


async def exists_site(db: AsyncSession, site_slug: str) -> D.Site | None:
    """
    Returns the site or None
    """
    query = select(D.Site).where(D.Site.slug == site_slug)
    result = await db.scalars(query)
    exists_site = result.one_or_none()

    if exists_site:
        return exists_site

    return None


async def create_site(db: AsyncSession, site: D.Site) -> P.DetailReturn:
    """
    Write all sites from netbox to database.
    Used by CLI
    """

    if not await exists_site(db, site.slug):
        db.add(site)
        await db.commit()
    else:
        raise AlreadyExistsError(MSG.SITE.ALREADY_EXISTS.format(slug=site.slug))

    # site = D.Site()
    # site.name = nb_site.get("name", "")
    # site.slug = nb_site.get("slug", "")
    # site.display = nb_site.get("display", "")
    # site.description = nb_site.get("description", "")
    print(MSG.SITE.CREATE, site.as_dict())
    return P.return_message(
        f"Successfully created site {site.slug}", result=site.as_dict()
    )


async def sync_sites_with_netbox(
    db: AsyncSession, nb_site_list: list[dict[str, Any]]
) -> P.DetailReturn:
    """
    Write all sites from netbox to database.
    Used by CLI
    """
    # try:
    #     async with AsyncNetboxCustom(config.NETBOX.ENDPOINT, config.NETBOX.TOKEN) as nb:
    #         # Load all sites from netbox
    #         try:
    #             nb_site_list = await nb.get_site_list()
    #         except ServiceError:
    #             raise UnreachbleError("Netbox not reachable!")
    # except httpx.ConnectError as e:
    #     raise UnreachbleError(str(e))

    # create or update all sites at our database
    for nb_site in nb_site_list:
        query = select(D.Site).where(D.Site.slug == nb_site["slug"])
        result = await db.scalars(query)
        site = result.one_or_none()

        if not site:
            site = D.Site()
            site.name = nb_site.get("name", "")
            site.slug = nb_site.get("slug", "")
            site.display = nb_site.get("display", "")
            site.description = nb_site.get("description", "")
            db.add(site)
            # print(f"created {site}")
        else:
            site.name = nb_site.get("name", "")
            site.display = nb_site.get("display", "")
            site.description = nb_site.get("description", "")

            print(MSG.SITE.UPDATED.format(site=site))
        await db.commit()

    # load all sites from DB and delete the ones which are not in netbox
    stmt = select(D.Site)
    result = await db.scalars(stmt)
    sites = result.all()

    for site in sites:
        # if found_site == None, the site at the database is not part of netbox anymore
        # and can be deleted
        found_site = [
            nb_site for nb_site in nb_site_list if nb_site["slug"] == site.slug
        ]

        if not found_site:
            query_devices = delete(D.Device).where(D.Device.site_id == site.id)
            await db.execute(query_devices)

            await db.delete(site)
            await db.commit()

        pass

    return P.return_message(
        "All locations have been successfully synchronized with NetBox."
    )
