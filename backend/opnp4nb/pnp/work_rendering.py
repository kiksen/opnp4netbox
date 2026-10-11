from typing import Any

from fastapi import Response
from fastapi.templating import Jinja2Templates
from netboxcustom.models import DeviceType

from .. import constants as C
from ..config import config
from ..helper.files import dump_xml_to_file
from ..helper.print import print as print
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
        C.PnpWork.TOKEN_AUTH: "token_auth.xml",
        C.PnpWork.DEVICE_AUTH: "device_auth.xml",
    }
    rendered_xml_str: str = jinja_templates.get_template(mapping[work]).render(
        jinja_data
    )

    dump_xml_to_file(rendered_xml_str, "answer")

    return Response(content=rendered_xml_str, media_type="application/xml")


async def render_bye(ctx: WorkContext[PnpResponseT]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info

    if config.SESSION_KEY:
        jinja_data["session_key"] = config.SESSION_KEY

    return await render_jinja_template(C.PnpWork.BYE, jinja_data)


async def render_device_info(ctx: WorkContext[PnpWorkRequest]) -> Response:
    return await render_jinja_template(C.PnpWork.DEVICEINFO, ctx.data.get_pnp_info)


async def render_topology(ctx: WorkContext[PnpWorkRequest]) -> Response:
    return await render_jinja_template(C.PnpWork.TOPOLOGY, ctx.data.get_pnp_info)


async def render_backoff(ctx: WorkContext[PnpWorkRequest]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data["seconds"] = 2
    return await render_jinja_template(C.PnpWork.BACKOFF, jinja_data)


async def render_image(ctx: WorkContext[PnpWorkRequest]) -> Response:
    infos: DeviceType = await ctx.nb.find_firmware_for_model(
        ctx.device.model_type, config.NETBOX.CF_FIRMWARE_FILENAME
    )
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

    if config.SESSION_KEY:
        jinja_data["session_key"] = config.SESSION_KEY

    jinja_data["command"] = "show running-config"
    return await render_jinja_template(C.PnpWork.EXEC, jinja_data)


async def render_token_auth(ctx: WorkContext[PnpWorkRequest]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    return await render_jinja_template(C.PnpWork.TOKEN_AUTH, jinja_data)


async def render_device_auth(ctx: WorkContext[PnpWorkRequest]) -> Response:
    jinja_data: dict[str, Any] = ctx.data.get_pnp_info
    jinja_data["challange"] = "TestMessage"
    return await render_jinja_template(C.PnpWork.DEVICE_AUTH, jinja_data)


async def render_work(ctx: WorkContext[PnpWorkRequest | PnpResponseT]) -> Response:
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
        C.PnpWork.TOKEN_AUTH: render_token_auth,
        C.PnpWork.DEVICE_AUTH: render_device_auth,
    }
    handler = mapping[ctx.device.work]
    return await handler(ctx)
