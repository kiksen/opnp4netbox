from ..config import config
from ..crud import device as dev
from ..crud import device_log as dev_log
from ..crud import system_log as system_log
from ..exceptions import MissingValueError, NotFoundError
from ..helper.logging_config import logger
from ..messages import MSG
from ..models.pnp_models import WorkRequestData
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
        print(
            f">>> find_site_for_ip_full IP='{ctx.device.ip_address}' filter={config.NETBOX.PREFIX_API_FILTER}"
        )
        site_slug, subnet = await ctx.nb.find_site_for_ip_full(
            ctx.device.ip_address, config.NETBOX.PREFIX_API_FILTER
        )

        message = MSG.PNP.SITE_FOUND.format(
            site_slug=site_slug,
            subnet=subnet,
            serial=ctx.device.serial_number,
            hostname=ctx.device.hostname,
        )
        logger.info(message)
        await dev_log.add_log_device_id(ctx.db, ctx.device.id, message)

    except (NotFoundError, MissingValueError) as e:
        print(f"-------------- {e}")
        message = MSG.PNP.LOOKUP_ERROR.format(
            message=e.message, serial=ctx.device.serial_number, ip=ctx.device.ip_address
        )
        logger.info(message)
        await dev_log.add_log_device_id(ctx.db, ctx.device.id, message)
        await system_log.add_log(ctx.db, message)
        site_slug = ""

    except Exception as e:
        message = MSG.PNP.NETBOX_ACCESS_ERROR.format(
            error=e,
            hostname=ctx.device.hostname,
            serial=ctx.device.serial_number,
            default_site=config.NETBOX.DEFAULT_SITE,
        )
        logger.info(message)
        await system_log.add_log(ctx.db, message)
        site_slug = ""
    #
    # Site slug nicht gefunden und default_site ist gesetzt
    #
    if not site_slug and not config.NETBOX.DEFAULT_SITE:
        logger.warning(MSG.PNP.NO_SITE_SLUG)

        raise ValueError(MSG.PNP.NO_SITE_CONFIGURED)
    elif not site_slug and config.NETBOX.DEFAULT_SITE:
        logger.warning(
            MSG.PNP.SITE_SLUG_FALLBACK.format(default_site=config.NETBOX.DEFAULT_SITE)
        )
        site_slug = config.NETBOX.DEFAULT_SITE

    # hier das Device dem Slug zuordnen
    ctx.device = await dev.update_device_site_by_siteSlug2(
        ctx.db, ctx.device, site_slug
    )
    logger.warning(
        MSG.PNP.ASSIGNING_SITE.format(
            serial=ctx.device.serial_number, site_slug=site_slug
        )
    )
