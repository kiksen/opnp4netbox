from typing import Callable

from .. import constants as C
from ..crud import device as dev
from ..helper.netbox import create_device_in_netbox, exists_device_in_netbox
from ..models.pnp_models import WorkResponseData
from .work_context import WorkContext


async def handle_deviceinfo(ctx: WorkContext[WorkResponseData]):
    #
    # Check if device exists in netbox!
    # The database is the source of truth if the device exists in netbox!
    # I don't query netbox since the api call is slow. / May be caching will help in the future.
    #
    # updates of hostname and other informatoin is done by update_device before the function ends. There is no need to do it here!
    #
    await dev.add_log_device_id(
        ctx.db, ctx.device.id, "Device delivered device information", "pnp-service"
    )

    if not await exists_device_in_netbox(ctx.nb, ctx.db, ctx.device):
        await create_device_in_netbox(ctx.nb, ctx.db, ctx.device, ctx.data.stack_list)
    else:
        await dev.add_log_device_id(
            ctx.db, ctx.device.id, "Device already exists in netbox", "pnp-service"
        )


async def handle_config(ctx: WorkContext[WorkResponseData]):
    """
    this method writes a log information to the device log

    :param ctx: Description
    :type ctx: WorkContext[WorkResponseData]
    """
    if ctx.data.error:
        await dev.add_log_device_id(
            ctx.db,
            ctx.device.id,
            f"Device picked up a configuration and installed it, but an error occured: {ctx.data.response_result} {ctx.data.service_log if ctx.data.error else ''}. (Work-Response)",
            preferred_username="pnp-service",
        )
    else:
        await dev.add_log_device_id(
            ctx.db,
            ctx.device.id,
            "Device picked up a configuration and installed it successfully. (Work-Response)",
            preferred_username="pnp-service",
        )


async def handle_exec(ctx: WorkContext[WorkResponseData]):
    pass


async def handle_topology(ctx: WorkContext[WorkResponseData]):
    if ctx.data.topology:
        ctx.device.topology = ctx.data.topology
        await ctx.db.commit()

    await dev.add_log_device_id(
        ctx.db,
        ctx.device.id,
        "Device delivered topology information",
        preferred_username="pnp-service",
    )


async def handle_backoff(ctx: WorkContext[WorkResponseData]):
    pass


async def handle_capability(ctx: WorkContext[WorkResponseData]):
    pass


async def handle_fault(ctx: WorkContext[WorkResponseData]):
    pass


async def handle_reload(ctx: WorkContext[WorkResponseData]):
    await dev.add_log_device_id(
        ctx.db,
        ctx.device.id,
        "Device was reloaded successfully (Work-Response)",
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
}


def get_work_response_handler(
    urn: str,
) -> Callable[[WorkContext[WorkResponseData]], None] | None:

    # returns None if urn is not found
    return URN_WORK_RESPONSE_HANDLERS.get(urn)
