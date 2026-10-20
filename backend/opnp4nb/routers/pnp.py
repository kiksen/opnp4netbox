import xmltodict
from fastapi import APIRouter, Depends, Request, Response
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..crud import system_log
from ..crud.device import (
    add_device,
    exists_device,
    update_device,
)
from ..dependencies import get_db, get_inventory_adapter
from ..exceptions import WrongValueError
from ..helper.files import dump_xml_to_file
from ..helper.logging_config import logger
from ..helper.print import print as print
from ..messages import MSG

# from ..models.pnp_models import WorkResponseData
from ..models.pnp_models import (
    PnpEnvelope,
    PnpResponseT,
    PnpWorkRequest,
)
from ..models.work_pnp_context import WorkContext
from ..pnp.flow_engine import complete_step, next_work, start_onboarding
from ..pnp.work_rendering import (
    render_bye,
    render_jinja_template,
)
from ..pnp.work_request_handler import determine_netbox_scope
from ..pnp.work_response_handler import get_work_response_handler
from ..ports.inventory_port import InventoryPort

pnp = APIRouter(prefix="/pnp")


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


@pnp.get(
    "/HELLO", summary="Reachability check of the pnp agent. Only used by a device!"
)
async def get_hello(request: Request):
    # the pnp agent checks with GET /pnp/HELLO if the server is reachable
    client = request.client.host if request.client else "-"
    logger.debug(f"/pnp/HELLO from {client}")
    return Response(status_code=200)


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
    if device:
        # committed by next_work
        device.auth_required = pnp_request.auth_required

    # Neues Gerät: anlegen, Netbox-Scope bestimmen, Onboarding-Flow (ZERO_DAY) starten
    if not device:
        device = await add_device(db, pnp_request.create_device())
        ctx = WorkContext[PnpWorkRequest](nb, db, pnp_request, device)
        await determine_netbox_scope(ctx)
        await start_onboarding(ctx)

    # aktueller Schritt des laufenden Flows oder BYE
    ctx = WorkContext[PnpWorkRequest](nb, db, pnp_request, device)
    return await next_work(ctx)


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

    print(pnp_response)
    print(dict_data)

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

    # needs to run before complete_step, the handlers read the current step from device.work
    handler = get_work_response_handler(pnp_response.response_urn, pnp_response.success)
    if handler is not None:
        await handler(ctx)

    # Ergebnis in den Flow schreiben, nächster Schritt kommt mit dem nächsten WORK-REQUEST
    await complete_step(ctx)

    # aktualisiert u.a. hostname wenn urn:device_info zurückkam
    await update_device(
        db, device, pnp_response, message=pnp_response.response_urn, verbose=True
    )

    return await render_bye(ctx)
