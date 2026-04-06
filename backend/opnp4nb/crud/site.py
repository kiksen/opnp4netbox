import netboxcustom as nbc
import pynetbox
import requests
from rich import print as print
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .. import constants as C
from ..config import config
from ..crud import base as B
from ..exceptions import AlreadyExistsError, UnreachbleError
from ..models import database_models as D
from ..models import pydantic_models as P


def get_sites_for_user(
    db: Session, user_oid: str, verbose: bool = False
) -> list[P.Site]:
    """
    Read all sites from database for a specific user.
    If the user is Admin, get all sites.
    If the user is something else, just the the assigned sites.
    Return array of dicts (id, slug).
    """

    user: D.User = B.get_userX(
        db, user_oid, B.GetUserType.oid, detailed_message="get_sites"
    )

    # print(f"{user.role.role}  {C.UserRoles.Admin}")

    if user.role.role == C.UserRoles.Admin:
        # get all sites
        query = select(D.Site)
        sites = db.scalars(query).all()

        retList = [P.Site.model_validate(site) for site in sites]
    else:
        # all other roles (!admin) get sites from user
        retList = [P.Site.model_validate(site) for site in user.sites]

    if verbose:
        print(retList)

    return retList


def get_sites_all(db: Session, verbose: bool = False) -> list[P.Site]:
    """
    Read all sites from database
    """

    # get all sites
    query = select(D.Site)
    sites = db.scalars(query).all()

    retList = [P.Site.model_validate(site) for site in sites]

    if verbose:
        print(retList)

    return retList


def exists_site(db: Session, site_slug: str) -> D.Site | None:
    """
    Returns the site or None
    """
    query = select(D.Site).where(D.Site.slug == site_slug)
    exists_site = db.scalars(query).one_or_none()

    if exists_site:
        return exists_site

    return None


def create_site(db: Session, site: D.Site) -> P.DetailReturn:
    """
    Write all sites from netbox to database.
    Used by CLI
    """

    if not exists_site(db, site.slug):
        db.add(site)
        db.commit()
    else:
        raise AlreadyExistsError(f"Site {site.slug} already exists!")

    # site = D.Site()
    # site.name = nb_site.get("name", "")
    # site.slug = nb_site.get("slug", "")
    # site.display = nb_site.get("display", "")
    # site.description = nb_site.get("description", "")
    print("Create Site ", site.as_dict())
    return P.return_message(
        f"Successfully created site {site.slug}", result=site.as_dict()
    )


def sync_sites_with_netbox(db: Session) -> P.DetailReturn:
    """
    Write all sites from netbox to database.
    Used by CLI
    """
    nb = nbc.nb_login(config.NETBOX.ENDPOINT, NETBOX_TOKEN=config.NETBOX.TOKEN)
    # Load all sites from netbox
    try:
        nb_site_list = nbc.get_site_list(nb)
    except requests.exceptions.RequestException:
        raise UnreachbleError("Netbox not reachable!")
    except pynetbox.core.query.RequestError as e:
        raise UnreachbleError(f"Netbox request failed: {e}")

    # create or update all sites at our database
    for nb_site in nb_site_list:
        query = select(D.Site).where(D.Site.slug == nb_site["slug"])
        site = db.scalars(query).one_or_none()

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

            print(f"updated {site}")
        db.commit()

    # load all sites from DB and delete the ones which are not in netbox
    stmt = select(D.Site)
    sites = db.scalars(stmt).all()

    for site in sites:
        # if found_site == None, the site at the database is not part of netbox anymore
        # and can be deleted
        found_site = [
            nb_site for nb_site in nb_site_list if nb_site["slug"] == site.slug
        ]

        if not found_site:
            query_devices = delete(D.Device).where(D.Device.site_id == site.id)
            db.execute(query_devices)

            db.delete(site)
            db.commit()

        pass

    return P.return_message(
        "All locations have been successfully synchronized with NetBox."
    )
