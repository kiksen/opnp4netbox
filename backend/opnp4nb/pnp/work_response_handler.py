from collections.abc import Awaitable, Callable
from typing import Any

from .. import constants as C
from ..config import config
from ..crud import config_file as CF
from ..crud import device_log as devlog
from ..crud import system_log as system_log
from ..crud import trusted_ca as TC
from ..crud.exec_result import add_exec_result
from ..exceptions import ChangeError, NotFoundError, UnreachbleError
from ..helper.install_remove import (
    has_prompt,
    install_succeeded,
    nothing_to_clean,
    parse_deleted_files,
    parse_files_to_delete,
    refused_as_non_interactive,
)
from ..helper.stack_prio import plan_stack_prio
from ..helper.sudi import verify_device_auth
from ..helper.trustpoints import parse_trustpoints
from ..helper.udi_parser import parse_udi_or_none
from ..messages import MSG
from ..models import flow_models as FM
from ..models import work_parameter_models as WP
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


async def queue_stack_prio(ctx: WorkContext[PnpDeviceInfoResponse], nb_id: int) -> None:
    """
    Flow STACK_PRIO: compare the stack of the device with the virtual chassis in netbox
    and append a SET_STACK_PRIO step for every switch whose priority differs.
    """
    run = ctx.device.flow_run
    if run is None:
        return

    if not ctx.data.stack_info.is_stack:
        await devlog.add_log_device_id(
            ctx.db,
            ctx.device.id,
            "Stack priority: device is not a stack, nothing to do",
            preferred_username=C.PNP_SERVICE_USER,
        )
        return

    try:
        vc = await ctx.nb.get_vc_members(nb_id)
    except (NotFoundError, UnreachbleError) as e:
        await devlog.add_log_device_id(
            ctx.db,
            ctx.device.id,
            f"Stack priority: could not load virtual chassis from netbox: {e}",
            preferred_username=C.PNP_SERVICE_USER,
        )
        return

    plan = plan_stack_prio(ctx.data.stack_info.stack, vc)
    if plan.problem:
        message = f"Stack priority: nothing changed. {plan.problem}"
    elif not plan.changes:
        message = "Stack priority: stack already matches netbox, nothing to do"
    else:
        for change in plan.changes:
            params = WP.WorkSetStackPrioParameter(
                switch=change.switch, priority=change.target
            )
            run.append(C.PnpWork.SET_STACK_PRIO, params.model_dump(mode="json"))
        message = "Stack priority: setting " + ", ".join(
            c.command for c in plan.changes
        )
    await devlog.add_log_device_id(
        ctx.db, ctx.device.id, message, preferred_username=C.PNP_SERVICE_USER
    )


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

    # if device exists in netbox. Nothign to do! return
    if device:
        run = ctx.device.flow_run
        if run is not None and run.name == FM.FlowName.STACK_PRIO:
            await queue_stack_prio(ctx, device["id"])
        return

    # create device in netbox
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


async def queue_default_config(ctx: WorkContext[PnpExecResponse]) -> None:
    """
    Append the DEFAULT_CONFIG steps to the running DAY0 flow.

    Called after SHOW_STARTUP found no startup-config. The default config is only
    sent if DEFAULT_SEND_DEFAULT_CONFIG is true.
    """
    if not config.DEFAULT_SEND_DEFAULT_CONFIG:
        return

    run = ctx.device.flow_run
    if run is None or run.name != FM.FlowName.DAY0:
        return

    default_config = await CF.get_default_config_db(ctx.db)
    if default_config is None:
        await devlog.add_log_device_id(
            ctx.db, ctx.device.id, MSG.PNP.NO_DEFAULT_CONFIG_CONFIGURED
        )
        return

    await devlog.add_log_device_id(ctx.db, ctx.device.id, MSG.PNP.DEFAULT_CONFIG)

    default_params = WP.WorkDefaultConfigParameter(
        config_id=default_config.id,
        apply_to="running",
        reload=False,
        abort_on_syntax_fault=True,
    )
    # append the steps of the DEFAULT_CONFIG flow the running flow does not have yet
    present = {e.work for e in run.entries}
    for work in FM.FLOWS[FM.FlowName.DEFAULT_CONFIG].steps:
        if work == C.PnpWork.DEFAULT_CONFIG:
            run.append(work, default_params.model_dump(mode="json"))
        elif work not in present:
            run.append(work)
    await ctx.db.commit()


def describe_install_remove_inactive(response: PnpExecResponse) -> str:
    """
    Log message for 'install remove inactive'. The device asks only if there is
    something to remove ("Nothing to clean" otherwise). The reply of the dialogue is
    the second entry of the log, the deleted files are confirmed one by one.
    """
    text = response.received_text
    command = "'install remove inactive'"

    if refused_as_non_interactive(text):
        return f"Device refused {command}: interactive command in a non-interactive context, the request needs the dialogue"

    if nothing_to_clean(text):
        return f"Device has no inactive files to remove ({command})"

    if not has_prompt(text):
        return (
            f"Device did not ask to remove files and found nothing to clean ({command})"
        )

    announced = len(parse_files_to_delete(text))
    if len(response.dialogue_log) < 2:
        return (
            f"Device asked to remove {announced} inactive file(s), but the question "
            f"was not answered ({command})"
        )

    deleted = len(parse_deleted_files(text))
    if install_succeeded(text):
        return f"Device removed {deleted} inactive file(s) ({command})"
    return (
        f"Device was told to remove {announced} inactive file(s) and deleted {deleted}, "
        f"but did not report success ({command})"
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
    elif ctx.device.work == C.PnpWork.SH_TRUSTPOINTS:
        label = config.CA_TRUSTPOINT_LABEL
        trustpoints = parse_trustpoints(ctx.data.received_text)
        if label in trustpoints:
            message = f"Trustpoint '{label}' found ({len(trustpoints)} trustpoints)"
            # nothing to install: skip the certificate install step of the flow
            flow = ctx.device.flow_run
            if flow is not None and flow.skip_pending(C.PnpWork.CERT_INSTALL):
                message += ", certificate install skipped"
        else:
            message = f"Trustpoint '{label}' not found (trustpoints: {', '.join(trustpoints) or 'none'})"
        await add_exec_result(ctx.db, ctx.device, ctx.data)
    elif ctx.device.work == C.PnpWork.SH_STACK:
        message = (
            f"Device delivered '{ctx.data.exec_send}' output "
            f"({len(ctx.data.received_text.splitlines())} lines)"
        )
        await add_exec_result(ctx.db, ctx.device, ctx.data)
    elif ctx.device.work == C.PnpWork.SET_STACK_PRIO:
        message = f"Device executed '{ctx.data.exec_send}'"
    elif ctx.device.work == C.PnpWork.SHOW_LOG:
        message = (
            f"Device delivered '{ctx.data.exec_send}' output "
            f"({len(ctx.data.received_text.splitlines())} lines)"
        )
        await add_exec_result(ctx.db, ctx.device, ctx.data)
    elif ctx.device.work == C.PnpWork.SHOW_STARTUP:
        if "startup-config is not present" in ctx.data.received_text:
            message = "Device has no startup-config (startup-config is not present)"
        else:
            message = (
                f"Device delivered startup-config "
                f"({len(ctx.data.received_text.splitlines())} lines)"
            )
        await add_exec_result(ctx.db, ctx.device, ctx.data)
        if "startup-config is not present" in ctx.data.received_text:
            await queue_default_config(ctx)
    elif ctx.device.work == C.PnpWork.INSTALL_REMOVE_INACTIVE:
        message = describe_install_remove_inactive(ctx.data)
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
        params = ctx.device.work_parameters or {}
        reason = verify_device_auth(
            challenge=params.get("challenge") or "",
            sudi_cert_b64=ctx.data.sudi_cert,
            challenge_response_b64=ctx.data.challenge_response,
            encryption_method=ctx.data.encryption_method,
            hashing_method=ctx.data.hashing_method,
            udi=ctx.device.udi,
            ca_pem=await TC.get_ca_bundle(ctx.db),
            check_certificate_validity=config.SUDI_CERT_VALIDITY_CHECK,
        )
        if reason is None:
            message = MSG.AUTH.DEVICE_AUTH_OK.format(
                serial=parse_udi_or_none(ctx.device.udi, "serial_number")
            )
        else:
            message = MSG.AUTH.DEVICE_AUTH_FAILED.format(reason=reason)
            # the router only finishes a still running step: the failed step cancels the rest
            if ctx.device.flow_run is not None and ctx.device.flow_run.running:
                ctx.device.flow_run.fail_current()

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


# :Mapping[str, WorkResponseHandler]
URN_WORK_RESPONSE_HANDLERS: dict[str, Any] = {
    C.URN.DEVICEINFO: handle_deviceinfo,
    C.URN.CONFIG: handle_config,
    C.URN.EXEC: handle_exec,
    C.URN.BACKOFF: handle_backoff,
    C.URN.CAPABILITY: handle_capability,
    C.URN.FAULT: handle_fault,
    C.URN.RELOAD: handle_reload,
    C.URN.TOPOLOGY: handle_topology,
    C.URN.IMAGE: handle_image,
    C.URN.DEVICE_SETUP: handle_device_setup,
    C.URN.TOKEN_AUTH: handle_token_auth,
    C.URN.DEVICE_AUTH: handle_device_auth,
    C.URN.CERT_INSTALL: handle_cert_install,
}

# These handlers write their own log message if the device reports success == False.
# All other handlers are skipped on error and handle_response_error is used instead.
# Fault responses have no success attribute (always False) and need their own handler.
HANDLERS_WITH_OWN_ERROR_HANDLING: set[str] = {
    C.URN.CONFIG,
    C.URN.EXEC,
    C.URN.IMAGE,
    C.URN.DEVICE_SETUP,
    C.URN.FAULT,
    C.URN.TOKEN_AUTH,
    C.URN.DEVICE_AUTH,
    C.URN.CERT_INSTALL,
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
