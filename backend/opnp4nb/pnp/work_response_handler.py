from collections.abc import Awaitable, Callable
from typing import Any

from .. import constants as C
from ..config import config
from ..crud import config_file as CF
from ..crud import device_log as devlog
from ..crud import flow
from ..crud import system_log as system_log
from ..crud.exec_result import add_exec_result
from ..exceptions import ChangeError, NotFoundError, UnreachbleError
from ..messages import MSG
from ..models.pnp_models import (
    PnpCertificateInstallResponse,
    PnpConfigResponse,
    PnpDeviceAuthResponse,
    PnpDeviceInfoResponse,
    PnpDeviceSetupResponse,
    PnpExecResponse,
    PnpFaultResponse,
    PnpImageResponse,
    PnpReloadResponse,
    PnpResponseT,
    PnpTokenAuthResponse,
    PnpTopologyResponse,
)
from ..models.work_pnp_context import WorkContext
from .work_rendering import get_clock


async def handle_deviceinfo(ctx: WorkContext[PnpDeviceInfoResponse]) -> None:
    #
    # Check if device exists in netbox!
    # The database is the source of truth if the device exists in netbox!
    # I don't query netbox since the api call is slow. / May be caching will help in the future.
    #
    # updates of hostname and other informatoin is done by update_device before the function ends. There is no need to do it here!
    #
    await devlog.add_log_device_id(
        ctx.db, ctx.device.id, "Device delivered device information", C.PNP_SERVICE_USER
    )
    device: dict[str, Any] | None = None

    try:
        # lookup device in netbox
        device = await ctx.nb.device_exists(ctx.device.serial_number)
        # found before opnp created it -> prepared in netbox (AUTO_CLAIM=prepared)
        if not ctx.device.exists_in_netbox:
            ctx.device.prepared_in_netbox = True
        ctx.device.exists_in_netbox = True

    except NotFoundError as e:
        message = f"Serial {ctx.device.serial_number} not found in netbox. {e}"
        await devlog.add_log_device_id(ctx.db, ctx.device.id, message)

    except Exception as e:
        await devlog.add_log_device_id(
            ctx.db,
            ctx.device.id,
            MSG.PNP.SERIAL_LOOKUP_ERROR.format(
                serial=ctx.device.serial_number, error=e
            ),
            preferred_username=C.PNP_SERVICE_USER,
        )

    # create device in netbox if it isn't prepared there
    if not device:
        await _create_in_netbox(ctx)

    # a prepared device needs the 0day steps as well
    await _insert_stack_info(ctx)
    await _insert_default_config(ctx)


async def _create_in_netbox(ctx: WorkContext[PnpDeviceInfoResponse]) -> None:
    try:
        # load sites, since they are not loaded by device_exists
        await ctx.db.refresh(ctx.device, ["site"])

        # slot: int = 0
        # role: str = ""
        # udi: str
        # mode: str = ""
        # priority: int = 0

        device_info_list: list[dict[str, Any]] = []
        for m in ctx.data.stack_info.stack:
            device_info_list.append(
                {
                    "name": ctx.data.hostname,
                    "slot": m.slot,
                    "priority": m.priority,
                    "serial": m.serial,
                    "device_type": m.model_type,
                }
            )
        # no stack information found, take the primary device information
        if len(device_info_list) == 0:
            device_info_list.append(
                {
                    "name": ctx.data.hostname,
                    "serial": ctx.data.serial,
                    "device_type": ctx.data.model_type,
                }
            )

        await ctx.nb.create_devices(
            device_info_list,
            ctx.device.site.slug or config.NETBOX.DEFAULT_SITE_SLUG,
            config.NETBOX.DEVICE_ROLE_SLUG,
            config.NETBOX.DEVICE_CREATION_DEFAULTS,
            create_vc=True,
            default_device_names=config.DEFAULT_DEVICE_NAMES,
        )

        await devlog.add_log_device_id(
            ctx.db,
            ctx.device.id,
            MSG.PNP.CREATED_IN_NETBOX.format(
                hostname=ctx.device.hostname,
                model=ctx.device.model_type,
                serial=ctx.device.serial_number,
                ip=ctx.device.ip_address,
            ),
            preferred_username=C.PNP_SERVICE_USER,
        )
        # Now device exists in netbox!
        ctx.device.exists_in_netbox = True

    except (ChangeError, UnreachbleError) as e:
        message = (
            f"Could not craete new device(s) in netbox! {ctx.device.serial_number} {e}"
        )
        await devlog.add_log_device_id(
            ctx.db,
            ctx.device.id,
            message,
            preferred_username=C.PNP_SERVICE_USER,
        )



async def _insert_stack_info(ctx: WorkContext[PnpDeviceInfoResponse]) -> None:
    """
    Onboarding of a stack: show the stack members (result in the device log).
    """
    run = await flow.get_active_run(ctx.db, ctx.device.id)
    if run is None or run.kind != C.FlowKind.ZERO_DAY:
        return
    if len(ctx.data.stack_info.stack) < 2:
        return

    await flow.insert_steps(
        ctx.db,
        ctx.device,
        [{"work": C.PnpWork.EXEC, "command": "show switch"}],
        inserted_by="stack-info",
        on_error=C.FlowOnError.CONTINUE,
    )


async def _insert_default_config(ctx: WorkContext[PnpDeviceInfoResponse]) -> None:
    # check if we need to send default config:
    # DEFAULT_SEND_DEFAULT_CONFIG needs to be true
    # current work needs to URN_DEVICEINFO
    # hostname and pnp profile needs to be both in the default list
    if (
        config.DEFAULT_SEND_DEFAULT_CONFIG
        # and isinstance(ctx.data, PnpDeviceInfoResponse)
        and ctx.data.hostname in config.DEFAULT_DEVICE_NAMES
        and ctx.data.pnp_profile_name in config.DEFAULT_PNP_PROFILES
    ):
        default_config = await CF.get_default_config_db(ctx.db)

        if default_config is None:
            await devlog.add_log_device_id(
                ctx.db,
                ctx.device.id,
                MSG.PNP.NO_DEFAULT_CONFIG_CONFIGURED,
            )
        else:
            await devlog.add_log_device_id(
                ctx.db,
                ctx.device.id,
                MSG.PNP.DEFAULT_CONFIG,
            )

            # last step of the run: certificate / device auth first, then the config
            await flow.insert_steps(
                ctx.db,
                ctx.device,
                [
                    {
                        "work": C.PnpWork.DEFAULT_CONFIG,
                        "config_id": default_config.id,
                        "apply_to": "running",
                        "reload": False,
                        "abort_on_syntax_fault": True,
                        "save_config": False,
                    }
                ],
                inserted_by="default-config",
                at_end=True,
            )
    elif config.DEFAULT_SEND_DEFAULT_CONFIG:
        message = "Default config not send: "
        message += (
            f"hostname ({ctx.data.hostname}) doesn't match {config.DEFAULT_DEVICE_NAMES}"
            if ctx.data.hostname not in config.DEFAULT_DEVICE_NAMES
            else ""
        )
        message += (
            f"\npnp-profile name ({ctx.data.pnp_profile_name}) doesn't match {config.DEFAULT_PNP_PROFILES}"
            if ctx.data.pnp_profile_name not in config.DEFAULT_PNP_PROFILES
            else ""
        )
        await devlog.add_log_device_id(
            ctx.db,
            ctx.device.id,
            message=message,
        )
    else:
        # Nothing do to. DEFAULT_SEND_DEFAULT_CONFIG == False
        pass


async def handle_config(ctx: WorkContext[PnpConfigResponse]) -> None:
    """
    this method writes a log information to the device log

    :param ctx: Description
    :type ctx: WorkContext[PnpResponseT]
    """

    print(f"HANDLE CONFIG {str(ctx.data.response_result)}")

    # error messages from data.pnp_service_info will be reflected in response_result
    await devlog.add_log_device_id(
        ctx.db,
        ctx.device.id,
        # message will be added in response_result
        message=ctx.data.response_result,
        preferred_username=C.PNP_SERVICE_USER,
    )


async def handle_exec(ctx: WorkContext[PnpExecResponse]) -> None:

    pnp_response = ctx.data

    if not pnp_response.success:
        # response_result falls back to "error" if the device sent no errorInfo
        message = (
            f"Device exec error ({ctx.device.work}): '{pnp_response.response_result}'"
            f" (Command: {pnp_response.exec_send})"
        )
    elif ctx.device.work == C.PnpWork.GET_RUNNING:
        lines = len(ctx.data.received_text.split("\n"))
        message = (
            f"Device delivered running config. Got {lines} lines of configuration!"
        )
        await add_exec_result(ctx.db, ctx.device, ctx.data)
    else:
        message = f"Device delivered exec content ({ctx.device.work}): {ctx.data.received_text} (Command: {ctx.data.exec_send})"

    await devlog.add_log_device_id(
        ctx.db,
        ctx.device.id,
        message,
        preferred_username=C.PNP_SERVICE_USER,
    )


async def handle_device_setup(ctx: WorkContext[PnpDeviceSetupResponse]) -> None:

    action = {
        C.PnpWork.WRITE_MEM: "write memory",
        C.PnpWork.WRITE_ERASE: "write erase",
    }.get(ctx.device.work, f"device setup ({ctx.device.work})")

    if not ctx.data.success:
        # response_result falls back to "error" if the device sent no errorInfo
        message = f"Device failed to execute '{action}': '{ctx.data.response_result}'"
    else:
        message = f"Device executed '{action}' successfully!"

    await devlog.add_log_device_id(
        ctx.db,
        ctx.device.id,
        message,
        preferred_username=C.PNP_SERVICE_USER,
    )


async def handle_token_auth(ctx: WorkContext[PnpTokenAuthResponse]) -> None:

    if not ctx.data.success:
        message = f"Token auth failed: '{ctx.data.response_result}'"
    elif not ctx.data.auth_token or ctx.data.token_length == 0:
        # device answers with success=1 but without a token if it has none
        message = "Token auth failed: device returned no auth token (token-length 0)"
    else:
        # don't write the token itself to the log
        message = f"Device delivered auth token (type: {ctx.data.token_type}, length: {ctx.data.token_length})"

    await devlog.add_log_device_id(
        ctx.db,
        ctx.device.id,
        message,
        preferred_username=C.PNP_SERVICE_USER,
    )


async def handle_device_auth(ctx: WorkContext[PnpDeviceAuthResponse]) -> None:

    if not ctx.data.success:
        message = f"Device auth failed: '{ctx.data.response_result}'"
    else:
        message = "Device answered device auth challenge"

    await devlog.add_log_device_id(
        ctx.db,
        ctx.device.id,
        message,
        preferred_username=C.PNP_SERVICE_USER,
    )


async def handle_cert_install(
    ctx: WorkContext[PnpCertificateInstallResponse],
) -> None:

    # CERT_INSTALL and CERT_REMOVE share the certificate-install urn
    label = config.CA_TRUSTPOINT_LABEL
    removed = ctx.device.work == C.PnpWork.CERT_REMOVE

    if not ctx.data.success:
        # response_result contains errorMessage and errorCode (e.g. 3309 clock not set)
        action = "Trustpoint removal" if removed else "Certificate install"
        message = f"{action} failed: '{ctx.data.response_result}'"
        if not removed:
            await _insert_clock_fix(ctx)
    elif removed:
        message = f"Device removed trustpoint '{label}'"
    else:
        message = f"Device installed CA certificate as trustpoint '{label}'"

    await devlog.add_log_device_id(
        ctx.db,
        ctx.device.id,
        message,
        preferred_username=C.PNP_SERVICE_USER,
    )


CLOCK_FIX = "clock-fix"


async def _insert_clock_fix(ctx: WorkContext[PnpCertificateInstallResponse]) -> None:
    """
    Error 3309 (clock not set): set the clock via cli and install the certificate again.
    Only once - a CERT_INSTALL inserted by the clock fix isn't fixed again.
    """
    if C.PNP_ERROR_CLOCK_NOT_SET not in ctx.data.response_result:
        return

    run = await flow.get_active_run(ctx.db, ctx.device.id)
    step = flow.current_step(run) if run else None
    if step is None or step["inserted_by"] == CLOCK_FIX:
        return

    clock = get_clock()
    command = (
        f"clock set {clock['hour']:02d}:{clock['min']:02d}:{clock['sec']:02d}"
        f" {clock['day']} {clock['month']} {clock['year']}"
    )
    ctx.recovered = await flow.insert_steps(
        ctx.db,
        ctx.device,
        [
            {"work": C.PnpWork.EXEC, "command": command},
            {"work": C.PnpWork.CERT_INSTALL},
        ],
        inserted_by=CLOCK_FIX,
    )


async def handle_topology(ctx: WorkContext[PnpTopologyResponse]) -> None:

    if ctx.data.elements:
        # write topology data to database
        ctx.device.topology = [e.model_dump() for e in ctx.data.elements]
        await ctx.db.commit()

    await devlog.add_log_device_id(
        ctx.db,
        ctx.device.id,
        "Device delivered topology information",
        preferred_username=C.PNP_SERVICE_USER,
    )


async def handle_backoff(ctx: WorkContext[PnpResponseT]) -> None:
    pass


async def handle_capability(ctx: WorkContext[PnpResponseT]) -> None:
    pass


async def handle_fault(ctx: WorkContext[PnpFaultResponse]) -> None:
    await devlog.add_log_device_id(
        ctx.db,
        ctx.device.id,
        MSG.PNP.FAULT.format(
            fault_string=ctx.data.fault_string,
            fault_code=ctx.data.fault_code,
            details=ctx.data.details,
        ),
        preferred_username=C.PNP_SERVICE_USER,
    )


async def handle_reload(ctx: WorkContext[PnpReloadResponse]) -> None:
    await devlog.add_log_device_id(
        ctx.db,
        ctx.device.id,
        "Device is now reloading!",
        preferred_username=C.PNP_SERVICE_USER,
    )


async def handle_image(ctx: WorkContext[PnpImageResponse]) -> None:

    if ctx.data.error_info:
        await devlog.add_log_device_id(
            ctx.db,
            ctx.device.id,
            f"Firmware install error: {ctx.data.error_info.error_message}",
            preferred_username=C.PNP_SERVICE_USER,
        )
    else:
        await devlog.add_log_device_id(
            ctx.db,
            ctx.device.id,
            "Firmware installation was successfull!",
            preferred_username=C.PNP_SERVICE_USER,
        )

    # render device_info after successfull image installation
    # if isinstance(pnp_response, PnpImageResponse) and pnp_response.success:
    #     await update_device_work_status(
    #         db,
    #         device,
    #         C.PnpWork.DEVICEINFO,
    #         C.PnpWorkStatus.WAITING,
    #         pnp_response.ip_address,
    #         "",
    #     )
    #     return await render_bye(ctx)


# :Mapping[str, WorkResponseHandler]
URN_WORK_RESPONSE_HANDLERS: dict[str, Any] = {
    C.URN_DEVICEINFO: handle_deviceinfo,
    C.URN_CONFIG: handle_config,
    C.URN_EXEC: handle_exec,
    C.URN_BACKOFF: handle_backoff,
    C.URN_CAPABILITY: handle_capability,
    C.URN_FAULT: handle_fault,
    C.URN_RELOAD: handle_reload,
    C.URN_TOPOLOGY: handle_topology,
    C.URN_IMAGE: handle_image,
    C.URN_DEVICE_SETUP: handle_device_setup,
    C.URN_TOKEN_AUTH: handle_token_auth,
    C.URN_DEVICE_AUTH: handle_device_auth,
    C.URN_CERT_INSTALL: handle_cert_install,
}

# These handlers write their own log message if the device reports success == False.
# All other handlers are skipped on error and handle_response_error is used instead.
# Fault responses have no success attribute (always False) and need their own handler.
HANDLERS_WITH_OWN_ERROR_HANDLING: set[str] = {
    C.URN_CONFIG,
    C.URN_EXEC,
    C.URN_IMAGE,
    C.URN_DEVICE_SETUP,
    C.URN_FAULT,
    C.URN_TOKEN_AUTH,
    C.URN_DEVICE_AUTH,
    C.URN_CERT_INSTALL,
}


async def handle_response_error(ctx: WorkContext[PnpResponseT]) -> None:
    # where the error is located in the xml is solved by the pnp models (error_info / response_result)
    await devlog.add_log_device_id(
        ctx.db,
        ctx.device.id,
        f"Device response {ctx.data.response_urn} ({ctx.device.work}) failed: '{ctx.data.response_result}'",
        preferred_username=C.PNP_SERVICE_USER,
    )


def get_work_response_handler(
    urn: str,
    success: bool,
) -> Callable[[WorkContext[PnpResponseT]], Awaitable[None]] | None:

    if not success and urn not in HANDLERS_WITH_OWN_ERROR_HANDLING:
        return handle_response_error

    # returns None if urn is not found
    return URN_WORK_RESPONSE_HANDLERS.get(urn)
