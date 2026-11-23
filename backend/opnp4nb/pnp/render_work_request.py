import ipaddress
import secrets
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from fastapi import Response
from fastapi.templating import Jinja2Templates

from .. import constants as C
from ..config import config
from ..crud import model_type as MT
from ..helper.files import dump_xml_to_file
from ..helper.print import print as print
from ..helper.stack_prio import stack_prio_command
from ..helper.sudi import DEVICE_AUTH_ENCRYPTION, DEVICE_AUTH_HASH
from ..models import work_parameter_models as WP
from ..models.pnp_models import PnpResponseT, PnpWorkRequest
from ..models.work_pnp_context import WorkContext

jinja_templates: Jinja2Templates = Jinja2Templates(
    directory=str(config.BASE_DIR / "templates")
)


async def render_jinja_template(
    work: C.PnpWork, jinja_data: dict[str, Any]
) -> Response:
    """
    Renderes the work template using jinja data as data-parameter
    Returns a FastAPI Response Object
    """
    mapping = {
        C.PnpWork.BYE: "bye.xml",
        C.PnpWork.DEVICEINFO: "device_info.xml",
        C.PnpWork.IMAGE: "image.xml",
        C.PnpWork.NETBOX_CONFIG: "load_config.xml",
        C.PnpWork.DEFAULT_CONFIG: "load_config.xml",
        C.PnpWork.RELOAD: "reload.xml",
        C.PnpWork.BACKOFF: "backoff.xml",
        C.PnpWork.EXEC: "exec.xml",
        C.PnpWork.TERMINATE: "terminate_pnp.xml",
        C.PnpWork.FILETRANSFER: "filetransfer.xml",
        C.PnpWork.TOPOLOGY: "topology.xml",
        C.PnpWork.WRITE_MEM: "device-setup-writeMemory.xml",
        C.PnpWork.WRITE_ERASE: "device-setup-writeErase.xml",
        C.PnpWork.GET_RUNNING: "exec.xml",
        C.PnpWork.SH_STACK: "exec.xml",
        C.PnpWork.SH_TRUSTPOINTS: "exec.xml",
        C.PnpWork.SHOW_STARTUP: "exec.xml",
        C.PnpWork.SHOW_LOG: "exec.xml",
        C.PnpWork.SET_STACK_PRIO: "exec.xml",
        C.PnpWork.INSTALL_REMOVE_INACTIVE: "exec.xml",
        C.PnpWork.TOKEN_AUTH: "token_auth.xml",
        C.PnpWork.DEVICE_AUTH: "device_auth.xml",
        C.PnpWork.CERT_INSTALL: "certificate_install.xml",
        C.PnpWork.CERT_REMOVE: "certificate_install.xml",
    }
    # usr / pwd for the <pnp> element, only if the device asked for it (authRequired)
    # and the connection is https - never send credentials in clear text
    credentials = (
        {"pnp_user": config.PNP_USER, "pnp_password": config.PNP_PASSWORD}
        if jinja_data.get("auth_required") and jinja_data.get("is_https")
        else {}
    )
    rendered_xml_str: str = jinja_templates.get_template(mapping[work]).render(
        credentials | jinja_data
    )

    dump_xml_to_file(rendered_xml_str, "send")

    return Response(content=rendered_xml_str, media_type="application/xml")


async def render_bye(ctx: WorkContext[PnpResponseT]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info

    return await render_jinja_template(C.PnpWork.BYE, jinja_data)


async def render_device_info(ctx: WorkContext[PnpWorkRequest]) -> Response:
    return await render_jinja_template(C.PnpWork.DEVICEINFO, ctx.data.get_pnp_info)


async def render_topology(ctx: WorkContext[PnpWorkRequest]) -> Response:
    return await render_jinja_template(C.PnpWork.TOPOLOGY, ctx.data.get_pnp_info)


def split_backoff_seconds(total: int) -> dict[str, int]:
    """
    The device rejects <seconds> above 59 ("seconds exceeds maximum"), so a longer
    delay has to be sent as hours, minutes and seconds.
    """
    hours, rest = divmod(max(total, 1), 3600)
    minutes, seconds = divmod(rest, 60)
    parts = {"hours": hours, "minutes": minutes, "seconds": seconds}
    return {key: value for key, value in parts.items() if value}


async def render_backoff(
    ctx: WorkContext[PnpWorkRequest], seconds: int | None = None
) -> Response:
    """seconds wins; otherwise the step parameter (manual BACKOFF flow), default 2."""
    params = ctx.device.work_parameters or {}
    total = seconds if seconds is not None else params.get("seconds", 2)
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data.update(split_backoff_seconds(total))
    return await render_jinja_template(C.PnpWork.BACKOFF, jinja_data)


async def render_image(ctx: WorkContext[PnpWorkRequest]) -> Response:
    infos = await MT.get_firmware_for_model(ctx.db, ctx.device.model_type)
    print(infos)
    sourceFilename: str = config.IMAGE_SERVER + infos.firmware_filename
    destFilename: str = f"{infos.flash}{infos.firmware_filename}"

    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data.update(
        {
            "reason": "Software installed via opnp4nb",
            "source": sourceFilename,
            "destination": destFilename,
        }
    )
    print(f"JINJA for Netbox: {jinja_data}")
    return await render_jinja_template(C.PnpWork.IMAGE, jinja_data)


async def render_default_config(
    ctx: WorkContext[PnpWorkRequest],
) -> Response:
    params = ctx.device.work_parameters or {}
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data.update(
        {
            "config_http_server": config.API_URL,
            "default_config_file": f"download/default/{ctx.device.uuid}",
            "target_config": params.get("apply_to", "running"),
            "reload": params.get("reload", False),
            "save_config": "true" if params.get("save_config", False) else "false",
        }
    )
    print(jinja_data)
    return await render_jinja_template(C.PnpWork.DEFAULT_CONFIG, jinja_data)


async def render_netbox_config(ctx: WorkContext[PnpWorkRequest]) -> Response:
    params = ctx.device.work_parameters or {}
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data.update(
        {
            "config_http_server": config.API_URL,
            "default_config_file": f"download/config/uuid/{ctx.device.uuid}",
            "target_config": params.get("apply_to", "running"),
            "reload": params.get("reload", False),
            "save_config": "true" if params.get("save_config", False) else "false",
        }
    )
    return await render_jinja_template(C.PnpWork.NETBOX_CONFIG, jinja_data)


async def render_reload(ctx: WorkContext[PnpWorkRequest]) -> Response:
    return await render_jinja_template(C.PnpWork.RELOAD, ctx.data.get_pnp_info)


async def render_terminate(ctx: WorkContext[PnpWorkRequest]) -> Response:
    return await render_jinja_template(C.PnpWork.TERMINATE, ctx.data.get_pnp_info)


async def render_exec(ctx: WorkContext[PnpWorkRequest]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data["command"] = "show cdp neighbors"
    return await render_jinja_template(C.PnpWork.EXEC, jinja_data)


async def render_filetransfer(ctx: WorkContext[PnpWorkRequest]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data["source"] = ""
    jinja_data["destination"] = ""
    return await render_jinja_template(C.PnpWork.FILETRANSFER, jinja_data)


async def render_write_mem(ctx: WorkContext[PnpWorkRequest]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    return await render_jinja_template(C.PnpWork.WRITE_MEM, jinja_data)


async def render_write_erase(ctx: WorkContext[PnpWorkRequest]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    return await render_jinja_template(C.PnpWork.WRITE_ERASE, jinja_data)


async def render_get_running(ctx: WorkContext[PnpWorkRequest]) -> Response:

    jinja_data: dict[str, Any] = ctx.data.get_pnp_info

    jinja_data["command"] = "show running-config"
    return await render_jinja_template(C.PnpWork.EXEC, jinja_data)


async def render_token_auth(ctx: WorkContext[PnpWorkRequest]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    return await render_jinja_template(C.PnpWork.TOKEN_AUTH, jinja_data)


async def render_device_auth(ctx: WorkContext[PnpWorkRequest]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    # fresh random challenge per request (64 hex chars)
    challenge = secrets.token_hex(32)
    jinja_data["challange"] = challenge
    jinja_data["encryption_method"] = DEVICE_AUTH_ENCRYPTION
    jinja_data["hash_method"] = DEVICE_AUTH_HASH

    # remember the challenge for the work-response (new dict -> JSON change is detected).
    # touch_device committed already, the response comes in a new session -> commit here.
    step = ctx.device.current_step
    if step is not None:
        step.parameters = WP.WorkDeviceAuthParameter(challenge=challenge).model_dump(
            mode="json"
        )
        await ctx.db.commit()
    return await render_jinja_template(C.PnpWork.DEVICE_AUTH, jinja_data)


# fixed english month abbreviations (like Catalyst Center), strftime("%b") depends on the locale
MONTH_NAMES = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)

# after the certificate install the device reconnects to the endpoint via https/443,
# after removing the trustpoint https can't be verified anymore -> back to http/80
RECONNECT_HTTPS = ("https", 443)
RECONNECT_HTTP = ("http", 80)


def get_clock(now: datetime | None = None) -> dict[str, Any]:
    """
    Current time (UTC) for the <set><clock> block of the certificate install.
    A device with a wrong clock rejects the certificate as not yet / no longer valid.
    """
    now = now or datetime.now(timezone.utc)
    return {
        "year": now.year,
        "month": MONTH_NAMES[now.month - 1],
        "day": now.day,
        "hour": now.hour,
        "min": now.minute,
        "sec": now.second,
    }


def get_reconnect(
    endpoint_url: str | None = None, https: bool = True
) -> dict[str, Any]:
    """
    <reconnect><primary-server> block of the certificate install: the device
    continues with the endpoint host via https/443 (install) or http/80 (uninstall).
    addr_type is the element name inside <server-address> (ipv4, ipv6 or host).
    """
    host = urlparse(endpoint_url or config.ENDPOINT_URL).hostname or ""
    try:
        addr_type = f"ipv{ipaddress.ip_address(host).version}"
    except ValueError:
        addr_type = "host"
    protocol, port = RECONNECT_HTTPS if https else RECONNECT_HTTP
    return {
        "protocol": protocol,
        "addr_type": addr_type,
        "host": host,
        "port": port,
    }


async def render_sh_stack(ctx: WorkContext[PnpWorkRequest]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data["command"] = "show pnp stack-info"
    return await render_jinja_template(C.PnpWork.SH_STACK, jinja_data)


async def render_sh_trustpoints(ctx: WorkContext[PnpWorkRequest]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data["command"] = "show crypto pki trustpoints | inc Trustpoint"
    return await render_jinja_template(C.PnpWork.SH_TRUSTPOINTS, jinja_data)


async def render_show_startup(ctx: WorkContext[PnpWorkRequest]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data["command"] = "show startup-config"
    return await render_jinja_template(C.PnpWork.SHOW_STARTUP, jinja_data)


async def render_show_log(ctx: WorkContext[PnpWorkRequest]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data["command"] = "show logging last 75"
    return await render_jinja_template(C.PnpWork.SHOW_LOG, jinja_data)


async def render_set_stack_prio(ctx: WorkContext[PnpWorkRequest]) -> Response:
    params = WP.WorkSetStackPrioParameter.model_validate(ctx.device.work_parameters)
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data["command"] = stack_prio_command(params.switch, params.priority)
    return await render_jinja_template(C.PnpWork.SET_STACK_PRIO, jinja_data)


# The command is interactive, so the dialogue is required: without it the device
# answers "% Interactive command cannot execute in non-interactive context" at once
# (with success="1") and does nothing. It asks "Do you want to remove the above
# files? [y/n]" only if there is something to remove.
#
# The first try expected "remove the above files". The device did not answer, nothing
# was deleted and the command ended after about 2 minutes (the question timed out).
# The prompt is "[y/n]" now. The reply is a plain "y": the prompt reads one character
# and needs no Enter (checked on the console). If the device does need it, the reply
# is "y" plus a newline.
# The install took 55 seconds to 2 minutes on a C9200CX, so the limit is 120 seconds.
INSTALL_REMOVE_INACTIVE_COMMAND = "install remove inactive y"
INSTALL_REMOVE_INACTIVE_DIALOGUES: list[dict[str, Any]] = [
    {
        # "expect": "[y/n]",
        "expect": "y/n",
        "match": "embedded",
        # "match": "trailing",
        # "case_sensitive": False,
        "reply": "y",
    }
]
INSTALL_REMOVE_INACTIVE_MAX_WAIT = "PT120S"


async def render_install_remove_inactive(
    ctx: WorkContext[PnpWorkRequest],
) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data["command"] = INSTALL_REMOVE_INACTIVE_COMMAND
    # jinja_data["dialogues"] = INSTALL_REMOVE_INACTIVE_DIALOGUES
    jinja_data["max_wait"] = INSTALL_REMOVE_INACTIVE_MAX_WAIT
    return await render_jinja_template(C.PnpWork.INSTALL_REMOVE_INACTIVE, jinja_data)


async def render_cert_install(ctx: WorkContext[PnpWorkRequest]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data.update(
        {
            "label": config.CA_TRUSTPOINT_LABEL,
            # relative, the device prefixes it with the current pnp server
            "uri": "ca/pem",
            "clock": get_clock(),
            "reconnect": get_reconnect(),
        }
    )
    return await render_jinja_template(C.PnpWork.CERT_INSTALL, jinja_data)


async def render_cert_remove(ctx: WorkContext[PnpWorkRequest]) -> Response:
    # same certificate-install request, but <uninstall> instead of <install>
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data.update(
        {
            "label": config.CA_TRUSTPOINT_LABEL,
            "uninstall": True,
            "reconnect": get_reconnect(https=False),
        }
    )
    return await render_jinja_template(C.PnpWork.CERT_REMOVE, jinja_data)


async def render_work(
    ctx: WorkContext[PnpWorkRequest] | WorkContext[PnpResponseT],
) -> Response:
    mapping: dict[C.PnpWork, Any] = {
        C.PnpWork.BYE: render_bye,
        C.PnpWork.DEVICEINFO: render_device_info,
        C.PnpWork.IMAGE: render_image,
        C.PnpWork.NETBOX_CONFIG: render_netbox_config,
        C.PnpWork.DEFAULT_CONFIG: render_default_config,
        C.PnpWork.RELOAD: render_reload,
        C.PnpWork.BACKOFF: render_backoff,
        C.PnpWork.EXEC: render_exec,
        C.PnpWork.TERMINATE: render_terminate,
        C.PnpWork.FILETRANSFER: render_filetransfer,
        C.PnpWork.TOPOLOGY: render_topology,
        C.PnpWork.WRITE_MEM: render_write_mem,
        C.PnpWork.WRITE_ERASE: render_write_erase,
        C.PnpWork.GET_RUNNING: render_get_running,
        C.PnpWork.SH_STACK: render_sh_stack,
        C.PnpWork.SH_TRUSTPOINTS: render_sh_trustpoints,
        C.PnpWork.SHOW_STARTUP: render_show_startup,
        C.PnpWork.SHOW_LOG: render_show_log,
        C.PnpWork.SET_STACK_PRIO: render_set_stack_prio,
        C.PnpWork.INSTALL_REMOVE_INACTIVE: render_install_remove_inactive,
        C.PnpWork.TOKEN_AUTH: render_token_auth,
        C.PnpWork.DEVICE_AUTH: render_device_auth,
        C.PnpWork.CERT_INSTALL: render_cert_install,
        C.PnpWork.CERT_REMOVE: render_cert_remove,
    }
    handler = mapping[ctx.device.work]
    return await handler(ctx)
