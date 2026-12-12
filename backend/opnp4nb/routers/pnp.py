from datetime import datetime, timezone

import xmltodict
from fastapi import APIRouter, Depends, Request, Response
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..config import config
from ..crud import device_log as devlog
from ..crud import system_log
from ..crud.device import (
    create_device_if_needed,
    ensure_sid,
    exists_device,
    touch_device,
    update_device,
)
from ..crud.flow import set_device_flow
from ..dependencies import get_db, get_inventory_adapter, require_allowed_ip
from ..exceptions import WrongValueError
from ..helper.files import dump_xml_to_file
from ..helper.logging_config import logger
from ..helper.print import print as print
from ..messages import MSG
from ..models import flow_models as FM
from ..models.database_models import Device

# from ..models.pnp_models import WorkResponseData
from ..models.pnp_models import (
    PnpBackoffResponse,
    PnpEnvelope,
    PnpResponseT,
    PnpWorkRequest,
)
from ..models.work_pnp_context import WorkContext
from ..pnp.backoff import backoff_seconds
from ..pnp.netbox_scope import determine_netbox_scope
from ..pnp.render_work_request import (
    render_backoff,
    render_bye,
    render_jinja_template,
    render_work,
)
from ..pnp.work_response_handler import get_work_response_handler
from ..ports.inventory_port import InventoryPort

pnp = APIRouter(prefix="/pnp", dependencies=[Depends(require_allowed_ip)])


def _device_ready_for_work(device: Device) -> bool:
    """
    A device can receive new work if it exists in netbox or its flow can run without netbox.
    """
    if device.exists_in_netbox or device.flow_run is None:
        return True
    return not FM.FLOWS[FM.FlowName(device.flow_run.name)].needs_netbox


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


def _is_https(request: Request) -> bool:
    """https behind a reverse proxy: x-forwarded-proto wins over the url scheme."""
    forwarded = request.headers.get("x-forwarded-proto")
    scheme = forwarded.split(",")[0].strip() if forwarded else request.url.scheme
    return scheme.lower() == "https"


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
    dump_xml_to_file(xml_str, "receive", "WORK-REQUEST")

    try:
        raw_xml = xmltodict.parse(xml_str)
        pnp_request = PnpWorkRequest.model_validate(raw_xml)
        pnp_request.ip_address = _set_ip_address(request)
        pnp_request.is_https = _is_https(request)
    except ValidationError as e:
        logger.debug(e)
        raise WrongValueError(f"{e}")

    device = await exists_device(db, pnp_request.serial, verbose=False)
    if device:
        # committed by touch_device in every path below
        device.auth_required = pnp_request.auth_required

    # Pfad A: Neues Gerät — anlegen, Netbox-Scope bestimmen, ersten Schritt von DAY0 anfordern
    # wenn kein https läuft, dann auch den 0day zero flow starten damit das Zertifikat installiert wird und die Verbindung auf https umstellt
    # ist ein Flow offen (pending/running) oder das Gerät beschäftigt, wird nicht auf DAY0 umgestellt

    # es gibt ein device + einen flow_run, dessen status pending oder running ist (also nicht fertig)
    flow_active = (
        device is not None
        and device.flow_run is not None
        and device.flow_run.status in (C.FlowStatus.PENDING, C.FlowStatus.RUNNING)
    )
    if not device or (not pnp_request.is_https and not flow_active):
        device = await create_device_if_needed(db, pnp_request.create_device())
        # the sid always comes from the server, never from the device
        ensure_sid(device)
        ctx = WorkContext[PnpWorkRequest](nb, db, pnp_request, device)
        await determine_netbox_scope(ctx)
        # neues Gerät durchläuft DAY0; der erste Schritt startet gleich hier
        flow = await set_device_flow(db, device, FM.FlowName.DAY0, commit=False)
        flow.start_next()
        await touch_device(
            ctx.db,
            ctx.device,
            pnp_request.ip_address,
            pnp_request.correlator,
            pnp_request.is_https,
            mark_active=True,
        )
        return await render_work(ctx)

    ensure_sid(device)

    # Flow: nächsten Schritt nur nachsehen. Er wird erst in Pfad B auf RUNNING gesetzt.
    flow = device.flow_run
    step = flow.current if flow else None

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
        # Flow-Schritt starten (RUNNING = WORKING); ohne Schritt bleibt das Gerät bei BYE
        if step and flow:
            flow.start_next()
        # a pending step means work: restart the backoff ramp
        await touch_device(
            db,
            device,
            pnp_request.ip_address,
            pnp_request.correlator,
            pnp_request.is_https,
            mark_active=step is not None,
        )
        ctx = WorkContext[PnpWorkRequest](nb, db, pnp_request, device)
        # idle device: after the fast phase BACKOFF instead of BYE
        if config.BACKOFF_ENABLE and device.work == C.PnpWork.BYE:
            seconds = backoff_seconds(
                device.idle_since, device.first_seen, datetime.now(timezone.utc)
            )
            if seconds is not None:
                return await render_backoff(ctx, seconds)
        return await render_work(ctx)

    # Pfad C: Gerät beschäftigt (WORKING) oder kein Netbox-Scope → BYE
    # Ein ausgegebener, noch nicht beantworteter Schritt wird wieder freigegeben (Retry)
    if flow:
        flow.reset_running()
    # touch_device aktualisiert auch last_seen und ip_address
    # bye doesn't need acorreclator ("")
    await touch_device(db, device, pnp_request.ip_address, "", pnp_request.is_https)
    # render_bye would create a type problem in VScode, becasue it is only for Pnp Work Response
    return await render_jinja_template(
        C.PnpWork.BYE, pnp_request.get_pnp_info | {"sid": device.sid}
    )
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
    dump_xml_to_file(xml_str, "receive", "WORK-RESPONSE")

    try:
        dict_data = xmltodict.parse(xml_str)
        pnp_response = PnpEnvelope.model_validate(dict_data).root
        pnp_response.ip_address = _set_ip_address(request)
        print("--------------------:", pnp_response)
    except ValidationError as e:
        print("pydantic error ----> ", e)
        # with XML_DUMP the message is already in the conversation file
        if not config.XML_DUMP:
            dump_xml_to_file(
                xml_str, "receive", "WORK-RESPONSE pydantic error", force=True
            )
        raise WrongValueError(str(e))

    # A device confirms every BACKOFF. That is no work: only note that the device is
    # alive (no log, no flow handling, no second commit), there are many of these.
    if isinstance(pnp_response, PnpBackoffResponse) and pnp_response.success:
        backoff_device = await exists_device(db, pnp_response.serial)
        if backoff_device:
            ensure_sid(backoff_device)
            await touch_device(
                db,
                backoff_device,
                pnp_response.ip_address,
                pnp_response.correlator,
                _is_https(request),
            )
            return await render_jinja_template(
                C.PnpWork.BYE, pnp_response.get_pnp_info | {"sid": backoff_device.sid}
            )

    print(pnp_response)
    print(dict_data)

    device = await exists_device(db, pnp_response.serial)

    if not device:
        # This should never happen!
        await system_log.add_log(
            db,
            MSG.PNP.DEVICE_NOT_FOUND.format(
                urn=pnp_response.response_urn, serial=pnp_response.serial
            ),
        )
        # unknown device: no server sid, never echo the one the device sent
        return await render_jinja_template(
            C.PnpWork.BYE, pnp_response.get_pnp_info | {"sid": None}
        )

    ensure_sid(device)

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

    # needs to run before the running step is finished, because device.work (current step) is part of ctx
    handler = get_work_response_handler(pnp_response.response_urn, pnp_response.success)
    if handler is not None:
        await handler(ctx)

    # Flow: laufenden Schritt abschließen; wird mit dem Update unten committet
    flow = device.flow_run
    step_finished = bool(flow and flow.running)
    if flow and flow.running:
        if pnp_response.success:
            flow.finish_current()
        else:
            flow.fail_current()  # Rest wird CANCELLED

    # Everything is finished. The device can take new work (next step of its flow)
    await touch_device(
        db,
        device,
        pnp_response.ip_address,
        pnp_response.correlator,
        _is_https(request),
        # the device also answers a BACKOFF with a WORK-RESPONSE, that is no activity
        mark_active=step_finished,
    )

    # aktualisiert u.a. hostname wenn urn:device_info zurückkam
    await update_device(
        db, device, pnp_response, message=pnp_response.response_urn, verbose=True
    )

    # ctx.pnp_info reads device.sid, so a sid rotated by a handler (device-auth) is sent
    return await render_bye(ctx)
