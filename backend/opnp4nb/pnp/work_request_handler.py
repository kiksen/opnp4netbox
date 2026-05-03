from typing import Callable

from .. import constants as C
from ..config import config
from ..crud import device as dev
from ..crud import system_log as system_log
from ..helper.logging_config import logger
from ..models.pnp_models import WorkRequestData
from ..ports.inventory_port import InventoryLookupError, InventoryNotFoundError
from .work_context import WorkContext


async def determine_netbox_scope(ctx: WorkContext[WorkRequestData]) -> None:
    """
    determine_netbox_scope uses the current device IP to determin the scope of the device. currenly only the "site" is supported,
    but future scopes should support all other scope type as well.

    :param ctx: Description
    """

    # query site
    #
    # Hier müssen ALLE exceptions abgefangen werden falls netbox nicht erreichbar ist oder falls das Gerät nicht gefunden wird.
    site_slug = ""
    try:
        site_slug = await ctx.nb.find_site_for_ip(
            ctx.device.ip_address, config.NETBOX.PREFIX_API_FILTER
        )
        logger.info(
            f"PNP {site_slug} found. {ctx.device.serial_number} {ctx.device.hostname}"
        )
    except (InventoryLookupError, InventoryNotFoundError) as e:
        message = f"PNP Error when looking up site {e.message}"
        logger.info(message)
        await dev.add_log_device_id(
            ctx.db,
            ctx.device.id,
            f"Can't lookup site in netbox! Try to assign it to {config.NETBOX.DEFAULT_SITE}",
        )
        await system_log.add_log(ctx.db, message)
        site_slug = ""

    except Exception as e:
        message = f"Error when accessing netbox {e} for device {ctx.device.hostname} / {ctx.device.serial_number}, try to assign it to {config.NETBOX.DEFAULT_SITE}"
        logger.info(message)
        await system_log.add_log(ctx.db, message)
        site_slug = ""
    #
    # Site slug nicht gefunden und default_site ist gesetzt
    #
    if not site_slug and not config.NETBOX.DEFAULT_SITE:
        logger.warning(
            "PNP Request: no site_slug nor config.NETBOX.DEFAULT_SITE found!"
        )

        raise ValueError(
            "(workrequest) No site_slug found via netbox and no NETBOX.DEFAULT_SITE configured."
        )
    elif not site_slug and config.NETBOX.DEFAULT_SITE:
        logger.warning(
            f"PNP Request: Site_slug could not be found via IP address. Setting {config.NETBOX.DEFAULT_SITE} as default slug!"
        )
        site_slug = config.NETBOX.DEFAULT_SITE

    # hier das Device dem Slug zuordnen
    ctx.device = await dev.update_device_site_by_siteSlug2(
        ctx.db, ctx.device, site_slug
    )
    logger.warning(f"PNP Response: assinging {ctx.device.serial_number} to {site_slug}")
