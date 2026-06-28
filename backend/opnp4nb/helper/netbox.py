# from typing import Any, Iterator

# import pynetbox
# import requests
# from sqlalchemy.ext.asyncio import AsyncSession

# from ..crud import system_log as system_log
# from ..exceptions import NotFoundError
# from ..helper.logging_config import logger
# from ..models import database_models as D
# from ..models import pydantic_models as P
# from ..models.pnp_models import WorkRequestData
# from ..pnp.work_context import WorkContext
# from ..ports.inventory_port import InventoryErrorBase, InventoryLookupError

# def get_nb() -> Iterator[pynetbox.api]:
#     nb = pynetbox.api(config.NETBOX.ENDPOINT, token=config.NETBOX.TOKEN)
#     try:
#         yield nb
#     finally:
#         pass


# def load_netbox_config(nb: pynetbox.api, hostname: str, serial: str) -> P.DeviceConfig:

#     config_str = nbc.get_rendered_config_bySerial(nb, serial)

#     return P.DeviceConfig(name=hostname, filename="", config=config_str.split("\n"))


# async def exists_device_in_netbox(
#     nb: pynetbox.api, db: AsyncSession, device: D.Device
# ) -> bool:
#     """
#     Checks if a device exists in netbox. Used if device_info is received
#     Return True/False
#     Returns false when an netbox error occourded. not ideal

#     """
#     try:
#         nbc.device_exists_bySerial(nb, device.serial_number)

#         # device was found!
#         device.exists_in_netbox = True
#         return True

#     except nbc.NetboxCustomNotFoundError:
#         message = f"Serial {device.serial_number} not found in netbox."
#         await dev.add_log_device_id(db, device.id, message)
#         logger.info(message)

#     except nbc.NetboxCustomLookupError as e:
#         message = f"Lookup error for serial {device.serial_number}! {e}"
#         await dev.add_log_device_id(db, device.id, message)
#         logger.info(message)

#     except requests.exceptions.RequestException as e:
#         logger.warning(
#             f"PNP Response: [{device.serial_number}] error checking device netbox {e}"
#         )
#         await dev.add_log_device_id(
#             db,
#             device.id,
#             f"PNP can't lookup device {e}",
#             preferred_username=C.PNP_SERVICE_USER,
#         )

#     return False


# async def create_device_in_netbox(
#     nb: pynetbox.api,
#     db: AsyncSession,
#     device: D.Device,
#     stack_list: list[dict[str, Any]],
# ) -> None:
#     """
#     Docstring for create_device_in_netbox

#     Diese Funktion wird gerufen wenn urn:device_info empfangen wird.
#     Diese Funktion legt das Gerät in Netbox an falls es noch nicht existiert. Es wird nur die erste Seriennummer überprüft.
#     Evtl. kann man den Punkt später ergänzen und beide Nummern prüfen.
#     """

#     # Guard if site is not assigned - write to global log!
#     if device.site_id is None:
#         log_msg = f"Device {device.serial_number} has not site assigned! Try find lost devicves! Can't create device in netbox"
#         logger.warning(log_msg)
#         await system_log.add_log(db, log_msg)
#         return

#     try:
#         nbc.createDevices(
#             nb,
#             device_info_list=stack_list,
#             site_slug=device.site.slug,
#             role_slug=config.NETBOX.DEVICE_ROLE_SLUG,
#             device_create_args=config.NETBOX.DEVICE_CREATION,
#             create_vc=True,
#         )
#         await dev.add_log_device_id(
#             db,
#             device.id,
#             f"{device.hostname}/{device.serial_number} was created in netbox.",
#             preferred_username=C.PNP_SERVICE_USER,
#         )
#         logger.info(
#             f"PNP Response: 'not exits_in_netbox' created in netbox: {device.hostname} {device.model_type} {device.serial_number} {device.ip_address}"
#         )
#         # Now device exists in netbox!
#         device.exists_in_netbox = True

#     except nbc.NetboxCustomCreateDeviceError as e:
#         logger.warning(
#             f"PNP Response: [{device.serial_number}] error creating device in netbox {e}"
#         )
#         await dev.add_log_device_id(
#             db,
#             device.id,
#             f"PNP Response: [{device.serial_number}] error creating device in netbox {e}",
#             preferred_username=C.PNP_SERVICE_USER,
#         )

#     except requests.exceptions.RequestException as e:
#         logger.warning(
#             f"PNP Response: [{device.serial_number}] error creating device in netbox {e}"
#         )
#         await dev.add_log_device_id(
#             db,
#             device.id,
#             f"PNP can't create device in netbox {e}",
#             preferred_username=C.PNP_SERVICE_USER,
#         )


# async def determine_netbox_scope(ctx: WorkContext[WorkRequestData]) -> None:
#     """
#     determine_netbox_scope uses the current device IP to determin the scope of the device. currenly only the "site" is supported,
#     but future scopes should support all other scope type as well.

#     :param ctx: Description
#     """

#     # query site
#     #
#     # Hier müssen ALLE exceptions abgefangen werden falls netbox nicht erreichbar ist oder falls das Gerät nicht gefunden wird.
#     site_slug = ""
#     try:
#         site_slug = await ctx.nb.find_site_for_ip(
#             ctx.device.ip_address, config.NETBOX.PREFIX_API_FILTER
#         )
#         logger.info(
#             f"PNP {site_slug} found. {ctx.device.serial_number} {ctx.device.hostname}"
#         )
#     except InventoryLookupError as e:
#         message = f"PNP Error when looking up site {e.message}"
#         logger.info(message)
#         await dev.add_log_device_id(
#             ctx.db,
#             ctx.device.id,
#             f"Can't lookup site in netbox! Try to assign it to {config.NETBOX.DEFAULT_SITE}",
#         )
#         await system_log.add_log(ctx.db, message)
#         site_slug = ""

#     except requests.exceptions.RequestException as e:
#         message = f"Error when accessing netbox {e} for device {ctx.device.hostname} / {ctx.device.serial_number}, try to assign it to {config.NETBOX.DEFAULT_SITE}"
#         logger.info(message)
#         await system_log.add_log(ctx.db, message)
#         site_slug = ""
#     #
#     # Site slug nicht gefunden und default_site ist gesetzt
#     #
#     if not site_slug and not config.NETBOX.DEFAULT_SITE:
#         logger.warning(
#             "PNP Request: no site_slug nor config.NETBOX.DEFAULT_SITE found!"
#         )

#         raise NotFoundError(
#             "(workrequest) No site_slug found via netbox and no NETBOX.DEFAULT_SITE configured."
#         )
#     elif not site_slug and config.NETBOX.DEFAULT_SITE:
#         logger.warning(
#             f"PNP Request: Site_slug could not be found via IP address. Setting {config.NETBOX.DEFAULT_SITE} as default slug!"
#         )
#         site_slug = config.NETBOX.DEFAULT_SITE

#     # hier das Device dem Slug zuordnen
#     ctx.device = await dev.update_device_site_by_siteSlug2(
#         ctx.db, ctx.device, site_slug
#     )
#     logger.warning(f"PNP Response: assinging {ctx.device.serial_number} to {site_slug}")
