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

# from ..models.pnp_models import WorkResponseData
from ..models.pnp_models import (
    PnpDeviceInfoResponse,
    PnpEnvelope,
    PnpImageResponse,
    PnpResponseT,
    PnpWorkRequest,
)
from ..models.work_pnp_context import WorkContext
from ..pnp.work_rendering import (
    render_bye,
    render_device_info,
    render_jinja_template,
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
    if request.client is not None:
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
        raw_xml = xmltodict.parse(xml_str)
        pnp_request = PnpWorkRequest.model_validate(raw_xml)
        pnp_request.ip_address = _set_ip_address(request)
    except ValidationError as e:
        logger.debug(e)
        raise WrongValueError(f"{e}")

    device = await exists_device(db, pnp_request.udi, verbose=False)

    # Pfad A: Neues Gerät — anlegen, Netbox-Scope bestimmen, DEVICEINFO anfordern
    if not device:
        device = await add_device(db, pnp_request.create_device())
        ctx = WorkContext[PnpWorkRequest](nb, db, pnp_request, device)
        await determine_netbox_scope(ctx)
        await update_device_work_status(
            ctx.db,
            ctx.device,
            C.PnpWork.DEVICEINFO,
            C.PnpWorkStatus.WAITING,
            pnp_request.ip_address,
            pnp_request.correlator,
        )
        return await render_device_info(ctx)

    # create context - so we can render bye
    ctx = WorkContext[PnpWorkRequest](nb, db, pnp_request, device)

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
        await update_device_work_status(
            db,
            device,
            device.work,
            new_status,
            pnp_request.ip_address,
            pnp_request.correlator,
        )
        ctx = WorkContext[PnpWorkRequest](nb, db, pnp_request, device)
        return await render_work(ctx)

    # Pfad C: Gerät beschäftigt (WORKING) oder kein Netbox-Scope → BYE
    # update_device_work_status aktualisiert auch last_seen und ip_address
    # bye doesn't need acorreclator ("")
    await update_device_work_status(
        db,
        device,
        C.PnpWork.BYE,
        C.PnpWorkStatus.WAITING,
        pnp_request.ip_address,
        "",
    )
    # render_bye would create a type problem in VScode, becasue it is only for Pnp Work Response
    return await render_jinja_template(C.PnpWork.BYE, pnp_request.get_pnp_info)
    # return await render_bye(ctx)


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
        pnp_response = PnpEnvelope.model_validate(dict_data).root
        pnp_response.ip_address = _set_ip_address(request)
        print("--------------------:", pnp_response)
    except ValidationError as e:
        print("pydantic error ----> ", e)
        dump_xml_to_file(xml_str, "pydantic", force=True, verbose=False)
        raise WrongValueError(str(e))

    device = await exists_device(db, pnp_response.udi)

    if not device:
        # This should never happen!
        await system_log.add_log(
            db,
            MSG.PNP.DEVICE_NOT_FOUND.format(
                urn=pnp_response.response_urn, serial=pnp_response.serial
            ),
        )
        return await render_jinja_template(C.PnpWork.BYE, pnp_response.get_pnp_info)

    if device.correlator == pnp_response.correlator:
        print("YES CORRELATOR PASST :) :) :)")

    ctx = WorkContext[PnpResponseT](nb, db, pnp_response, device)

    logger.info(
        MSG.PNP.RESPONSE_INFO.format(
            urn=pnp_response.response_urn,
            result="Success"
            if pnp_response.success
            else (
                pnp_response.error_info.error_message
                if pnp_response.error_info
                else "Error - error_info empty"
            ),
            hostname=getattr(pnp_response, "hostname", ""),
            model=pnp_response.model_type,
            serial=pnp_response.serial,
            ip=pnp_response.ip_address,
        )
    )

    handler = get_work_response_handler(pnp_response.response_urn)
    if handler is not None:
        await handler(ctx)

    # aktualisiert u.a. hostname wenn urn:device_info zurückkam
    await update_device(
        db, device, pnp_response, message=pnp_response.response_urn, verbose=True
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

    # check if we need to send default config:
    # DEFAULT_SEND_DEFAULT_CONFIG needs to be true
    # current work needs to URN_DEVICEINFO
    # hostname and pnp profile needs to be both in the default list
    if (
        config.DEFAULT_SEND_DEFAULT_CONFIG
        and isinstance(pnp_response, PnpDeviceInfoResponse)
        and pnp_response.hostname in config.DEFAULT_DEVICE_NAMES
        and pnp_response.pnp_profile_name in config.DEFAULT_PNP_PROFILES
    ):
        await devlog.add_log_device_id(
            db,
            device.id,
            MSG.PNP.DEFAULT_CONFIG,
        )

        await update_device_work_status(
            db,
            device,
            C.PnpWork.DEFAULT_CONFIG,
            C.PnpWorkStatus.WAITING,
            pnp_response.ip_address,
            "",
        )

        return await render_bye(ctx)

    # Everything is finished. The device can take new work
    await update_device_work_status(
        db,
        device,
        C.PnpWork.BYE,
        C.PnpWorkStatus.WAITING,
        pnp_response.ip_address,
        pnp_response.correlator,
        verbose=True,
    )

    return await render_bye(ctx)
