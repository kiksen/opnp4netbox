import xmltodict
from fastapi import APIRouter, Depends, Request, Response
from pydantic import ValidationError
from rich import print as print
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..config import config
from ..crud import device_log as devlog
from ..crud import system_log
from ..crud.device import (
    add_device,
    exists_device,
    update_device,
    update_device_work_status,
)
from ..dependencies import get_db, get_inventory_adapter
from ..exceptions import WrongValueError
from ..helper.files import dump_xml_to_file
from ..helper.logging_config import logger
from ..messages import MSG
from ..models.database_models import Device
from ..models.pnp_models import WorkRequestData, WorkResponseData
from ..models.pydantic_models import PnpEnvelope, PnpResponseT
from ..pnp.work_context import WorkContext
from ..pnp.work_rendering import (
    render_bye,
    render_default_config,
    render_device_info,
    render_work,
)
from ..pnp.work_request_handler import determine_netbox_scope
from ..pnp.work_response_handler import get_work_response_handler
from ..ports.inventory_port import InventoryPort

pnp = APIRouter(prefix="/pnp")


def _device_ready_for_work(device: Device) -> bool:
    """
    A device can receive new work if it exists in netbox or the work task can be executed without netbox.
    """
    return device.exists_in_netbox or device.work in C.PnpWorkWithoutNetbox


def _set_ip_address(request: Request):
    """
    sets an ip address. Gets information from request.

    :param self: Description
    :param request: Description
    :type request: Request
    """
    if hasattr(request.client, "host"):
        return request.client.host
    return "0.0.0.0"


@pnp.get("/", summary="Returns {'Hello': 'World'}")
async def read_root():
    return {"Hello": "World"}


@pnp.post("/WORK-REQUEST", summary="Device asks for work via XML opnpPnp message!")
async def post_work_request(
    request: Request,
    db: AsyncSession = Depends(get_db),
    nb: InventoryPort = Depends(get_inventory_adapter),
) -> Response:
    """
    This is not  a REST json message.

    Check out Ciscos documentation!
    """
    body = await request.body()
    xml_str = body.decode("utf-8")
    dump_xml_to_file(xml_str, "get-wr")

    try:
        # IP wird von außen gesetzt, damit der Konstruktor kein Request-Objekt braucht (einfacheres Testen)
        data = WorkRequestData(xml_str)
        data.set_ip_address(request)
    except ValueError as e:
        await system_log.add_log(db, f"{e}", preferred_username=C.PNP_SERVICE_USER)
        raise WrongValueError(f"{e}")

    device = await exists_device(db, data, verbose=False)

    # Pfad A: Neues Gerät — anlegen, Netbox-Scope bestimmen, DEVICEINFO anfordern
    if not device:
        device = await add_device(db, data.create_device())
        ctx = WorkContext[WorkRequestData](nb, db, data, device)
        await determine_netbox_scope(ctx)
        await update_device_work_status(
            ctx.db, ctx.device, C.PnpWork.DEVICEINFO, C.PnpWorkStatus.WAITING, ctx.data
        )
        return render_device_info(data)

    # Pfad B: Bekanntes Gerät, bereit für neue Arbeit (WAITING + Netbox oder WorkWithoutNetbox)
    if _device_ready_for_work(device) and device.work_status == C.PnpWorkStatus.WAITING:
        if device.work != C.PnpWork.BYE:
            await devlog.add_log_device_id(
                db,
                device.id,
                MSG.PNP.WORK_REQUEST.format(device=device.hostname, work=device.work),
                preferred_username=C.PNP_SERVICE_USER,
            )
        # BYE bleibt WAITING; sonst → WORKING
        new_status = (
            C.PnpWorkStatus.WAITING
            if device.work == C.PnpWork.BYE
            else C.PnpWorkStatus.WORKING
        )
        await update_device_work_status(db, device, device.work, new_status, data)
        ctx = WorkContext[WorkRequestData](nb, db, data, device)
        return await render_work(ctx)

    # Pfad C: Gerät beschäftigt (WORKING) oder kein Netbox-Scope → BYE
    # update_device_work_status aktualisiert auch last_seen / ip_address / correlator
    await update_device_work_status(
        db, device, C.PnpWork.BYE, C.PnpWorkStatus.WAITING, data
    )
    return render_bye(data)


@pnp.post("/WORK-RESPONSE", summary="Device  sends a response after it did some work.")
async def post_work_response(
    request: Request,
    db: AsyncSession = Depends(get_db),
    nb: InventoryPort = Depends(get_inventory_adapter),
) -> Response:
    """
    This it not a REST json messsage.

    Check out Ciscos documentation!
    """

    body = await request.body()
    xml_str = body.decode("utf-8")
    dump_xml_to_file(xml_str, "resp")

    try:
        dict_data = xmltodict.parse(xml_str)
        res = PnpEnvelope.model_validate(dict_data).root

        res.ip_addr = _set_ip_address(request)
        print("RES RES RES :", res)
    except ValidationError as e:
        print("pydantic error ----> ", e)
        dump_xml_to_file(xml_str, "pydantic", force=True, verbose=False)

    try:
        data = WorkResponseData(xml_str)
        # IP wird von außen gesetzt, damit der Konstruktor kein Request-Objekt braucht (einfacheres Testen)
        data.set_ip_address(request)
    except (ValueError, ValidationError) as e:
        await system_log.add_log(db, f"{e}")
        raise WrongValueError(f"{e}")

    device = await exists_device(db, res.udi)

    if not device:
        await system_log.add_log(
            db,
            MSG.PNP.DEVICE_NOT_FOUND.format(
                urn=data.response_urn, serial=data.serial_number
            ),
        )
        return render_bye(data)

    ctx = WorkContext[WorkResponseData](nb, db, data, device)

    logger.info(
        MSG.PNP.RESPONSE_INFO.format(
            urn=data.response_urn,
            result="Success"
            if data.success
            else (
                data.pnp_error_info.errorMessage
                if data.pnp_error_info
                else "Error - pnp_error_info empty"
            ),
            hostname=data.hostname,
            model=data.model_type,
            serial=data.serial_number,
            ip=data.ip_address,
        )
    )
    logger.debug(
        "DATA   response_urn=%s correlator=%s", data.response_urn, data.correlator
    )
    logger.debug(
        "DEVICE response_urn=%s correlator=%s",
        device.last_work_response_urn,
        device.correlator,
    )

    handler = get_work_response_handler(data.response_urn)
    if handler is not None:
        await handler(ctx)

    # aktualisiert u.a. hostname wenn urn:device_info zurückkam
    await update_device(db, device, data, message=data.response_urn, verbose=True)

    # check if we need to send default config:
    # DEFAULT_SEND_DEFAULT_CONFIG needs to be true
    # current work needs to URN_DEVICEINFO
    # hostname and pnp profile needs to be both in the default list
    print(data.hostname, "   ", data.pnp_profile_name)
    if (
        (config.DEFAULT_SEND_DEFAULT_CONFIG)
        and (data.response_urn == C.URN_DEVICEINFO)
        and (
            data.hostname in config.DEFAULT_DEVICE_NAMES
            and data.pnp_profile_name in config.DEFAULT_PNP_PROFILES
        )
    ):
        await devlog.add_log_device_id(
            db, device.id, "Sending default config - device has default settings!"
        )

        await update_device_work_status(
            db, device, C.PnpWork.DEFAULT_CONFIG, C.PnpWorkStatus.WAITING, data
        )
        return render_default_config(data)

    # Everything is finished. The device can take new work
    await update_device_work_status(
        db, device, C.PnpWork.BYE, C.PnpWorkStatus.WAITING, data, verbose=True
    )

    return render_bye(data)
