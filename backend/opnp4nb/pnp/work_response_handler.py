from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import RootModel

from .. import constants as C
from ..config import config
from ..crud import device_log as devlog
from ..crud import system_log as system_log
from ..exceptions import ChangeError, NotFoundError
from ..helper.logging_config import logger
from ..messages import MSG
from ..models.pnp_models import WorkResponseData
from ..models.pydantic_models import PnpTopologyElement
from .work_context import WorkContext


async def handle_deviceinfo(ctx: WorkContext[WorkResponseData]) -> None:
    #
    # Check if device exists in netbox!
    # The database is the source of truth if the device exists in netbox!
    # I don't query netbox since the api call is slow. / May be caching will help in the future.
    #
    # updates of hostname and other informatoin is done by update_device before the function ends. There is no need to do it here!
    #
    await devlog.add_log_device_id(
        ctx.db, ctx.device.id, "Device delivered device information", "pnp-service"
    )
    device: dict[str, Any] | None = None

    try:
        device = await ctx.nb.device_exists(ctx.device.serial_number)
        ctx.device.exists_in_netbox = True

        # Logentry is not needed
        # await dev.add_log_device_id(
        #     ctx.db,
        #     ctx.device.id,
        #     f"Device {ctx.device.hostname}/{ctx.device.serial_number} already exists!",
        # )

    except NotFoundError as e:
        message = f"Serial {ctx.device.serial_number} not found in netbox. {e}"
        await devlog.add_log_device_id(ctx.db, ctx.device.id, message)
        logger.info(message)

    except Exception as e:
        logger.warning(
            MSG.PNP.SERIAL_LOOKUP_ERROR.format(serial=ctx.device.serial_number, error=e)
        )
        await devlog.add_log_device_id(
            ctx.db,
            ctx.device.id,
            MSG.PNP.SERIAL_LOOKUP_ERROR.format(
                serial=ctx.device.serial_number, error=e
            ),
            preferred_username="pnp-service",
        )

    # if device exists, return
    if device:
        return

        #
        # data füllen
        #
    try:
        # load sites, since they are not loaded by device_exists
        await ctx.db.refresh(ctx.device, ["site"])

        await ctx.nb.create_devices(
            ctx.data.stack_list,
            ctx.device.site.slug or config.NETBOX.DEFAULT_SITE_SLUG,
            config.NETBOX.DEVICE_ROLE_SLUG,
            config.NETBOX.DEVICE_CREATION_DEFAULTS,
        )

        await devlog.add_log_device_id(
            ctx.db,
            ctx.device.id,
            f"{ctx.device.hostname}/{ctx.device.serial_number} was created in netbox.",
            preferred_username="pnp-service",
        )
        logger.info(
            MSG.PNP.CREATED_IN_NETBOX.format(
                hostname=ctx.device.hostname,
                model=ctx.device.model_type,
                serial=ctx.device.serial_number,
                ip=ctx.device.ip_address,
            )
        )
        # Now device exists in netbox!
        ctx.device.exists_in_netbox = True

    except ChangeError as e:
        message = (
            f"Could not craete new device(s) in netbox! {ctx.device.serial_number} {e}"
        )
        logger.warning(message)
        await devlog.add_log_device_id(
            ctx.db,
            ctx.device.id,
            message,
            preferred_username="pnp-service",
        )


async def handle_config(ctx: WorkContext[WorkResponseData]) -> None:
    """
    this method writes a log information to the device log

    :param ctx: Description
    :type ctx: WorkContext[WorkResponseData]
    """
    if ctx.data.error:
        await devlog.add_log_device_id(
            ctx.db,
            ctx.device.id,
            f"Device picked up a configuration and installed it, but an error occured: {ctx.data.response_result} {ctx.data.service_log if ctx.data.error else ''}. (Work-Response)",
            preferred_username="pnp-service",
        )
    else:
        await devlog.add_log_device_id(
            ctx.db,
            ctx.device.id,
            "Device picked up a configuration and installed it successfully. (Work-Response)",
            preferred_username="pnp-service",
        )


async def handle_exec(ctx: WorkContext[WorkResponseData]) -> None:
    pass


async def handle_topology(ctx: WorkContext[WorkResponseData]) -> None:
    if ctx.data.pnp_topology:
        ctx.device.topology = [e.model_dump() for e in ctx.data.pnp_topology]
        await ctx.db.commit()

    await devlog.add_log_device_id(
        ctx.db,
        ctx.device.id,
        "Device delivered topology information",
        preferred_username="pnp-service",
    )


async def handle_backoff(ctx: WorkContext[WorkResponseData]) -> None:
    pass


async def handle_capability(ctx: WorkContext[WorkResponseData]) -> None:
    pass


async def handle_fault(ctx: WorkContext[WorkResponseData]) -> None:
    pass


async def handle_reload(ctx: WorkContext[WorkResponseData]) -> None:
    await devlog.add_log_device_id(
        ctx.db,
        ctx.device.id,
        "Device is now reloading!",
        preferred_username="pnp-service",
    )


async def handle_image(ctx: WorkContext[WorkResponseData]) -> None:

    if ctx.data.error:
        await devlog.add_log_device_id(
            ctx.db,
            ctx.device.id,
            f"Firmware install error: {ctx.data.errorStr}",
            preferred_username="pnp-service",
        )


# :Mapping[str, WorkResponseHandler]
URN_WORK_RESPONSE_HANDLERS = {
    C.URN_DEVICEINFO: handle_deviceinfo,
    C.URN_CONFIG: handle_config,
    C.URN_EXEC: handle_exec,
    C.URN_BACKOFF: handle_backoff,
    C.URN_CAPABILITY: handle_capability,
    C.URN_FAULT: handle_fault,
    C.URN_RELOAD: handle_reload,
    C.URN_TOPOLOGY: handle_topology,
    C.URN_IMAGE: handle_image,
}


def get_work_response_handler(
    urn: str,
) -> Callable[[WorkContext[WorkResponseData]], Awaitable[None]] | None:

    # returns None if urn is not found
    return URN_WORK_RESPONSE_HANDLERS.get(urn)
