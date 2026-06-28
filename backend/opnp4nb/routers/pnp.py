from fastapi import APIRouter, Depends, Request, Response
from rich import print as print
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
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
from ..models.pnp_models import WorkRequestData, WorkResponseData
from ..pnp.work_context import WorkContext
from ..pnp.work_rendering import render_bye, render_device_info, render_work
from ..pnp.work_request_handler import determine_netbox_scope
from ..pnp.work_response_handler import get_work_response_handler
from ..ports.inventory_port import InventoryPort

pnp = APIRouter(prefix="/pnp")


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
    # print(datetime.now())

    body = await request.body()  # bytes
    xml_str = body.decode("utf-8")
    dump_xml_to_file(xml_str, "get-wr")

    try:
        data = WorkRequestData(xml_str)
        data.set_ip_address(request)
    except ValueError as e:
        await system_log.add_log(db, f"{e}", preferred_username=C.PNP_SERVICE_USER)
        raise WrongValueError(f"{e}")

    # we set the ip from outsite of data/WorkRequestDate, so we don't need to pass request to the constructor, which makes testing easier

    # None or device!
    device = await exists_device(db, data, verbose=False)

    #
    # das device exitiert in der DB und in Netbox - Jetzt kann neue Arbeit verteilt werden!
    #
    # Außer das device existiert in der DB und NICHT in Netbox (oder device.exists_in_netbox == false),
    # dann darf DEVICE_INFO laufen, sonst wird das device niemals angelegt. Dieser Zustand kann entstehen wenn Netbox nicht erreichbar ist
    #
    # Muss ein device überhaupt existieren damit man work ausführen
    # kann?
    # Ja, es macht Sinn, zwar laufen CDP oder ähnliche Dinge ohne Netbox, aber die Logic wird sonst schwer
    #
    if (device and device.exists_in_netbox) or (
        device
        and not device.exists_in_netbox
        and device.work in C.PnpWorkWithoutNetbox
        and device.work_status == C.PnpWorkStatus.WAITING
    ):
        #
        # prüfen ob neue Arbeit vorliegt
        #
        # Status == Waiting.  Es ist möglich neue Arbeit ans Device zu schicken.
        # Status == Working -> Das device ist gerade dabei einen Auftrag auszuführen
        #
        if device.work_status == C.PnpWorkStatus.WAITING:
            #
            # log only work which is not "BACKOFF" to not trash up our log db table
            #
            if device.work != C.PnpWork.BYE:
                await devlog.add_log_device_id(
                    db,
                    device.id,
                    f"Device picks up {device.work} (Work-Request)",
                    preferred_username="pnp-service",
                )
                logger.info(
                    MSG.PNP.WORK_REQUEST.format(device=device, work=device.work)
                )

            #
            # bye zeigt nie working an. nur waiting
            #
            if device.work != C.PnpWork.BYE:
                await update_device_work_status(
                    db, device, device.work, C.PnpWorkStatus.WORKING, data
                )
            else:
                await update_device_work_status(
                    db, device, device.work, C.PnpWorkStatus.WAITING, data
                )

            ctx = WorkContext[WorkRequestData](nb, db, data, device)
            return await render_work(ctx)

    # Um einen neuen Arbeitsauftrag an das Device zu geben muss das Device in der DB und in Netbox vorhanden sein,
    # da sonst keine Configs oder Firmware Infos vorliegen
    # If device doesn't exist in database
    if not device:
        # add device to DB. Deshalb ist die IP in device danach vorhanden.
        device = await add_device(db, data.create_device())

        ctx = WorkContext[WorkRequestData](nb, db, data, device)

        # determine_netbox_scope (was here)
        await determine_netbox_scope(ctx)
        # after the device was created in the database we ask for the DEVICEINFO to create the device in netbox
        await update_device_work_status(
            ctx.db, ctx.device, C.PnpWork.DEVICEINFO, C.PnpWorkStatus.WAITING, ctx.data
        )

        return render_device_info(data)

    # Status auf waiting setzen wenn bye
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
        data = WorkResponseData(xml_str)

    except ValueError as e:
        await system_log.add_log(db, f"{e}")
        raise WrongValueError(f"{e}")

    # we set the ip from outsite of data/workResponseDate, so we don't need to pass request to the constructor, which makes testing easier
    data.set_ip_address(request)

    device = await exists_device(db, data)

    #
    # Check if deice exists in database. It should be there
    #
    if not device:
        await system_log.add_log(
            db,
            MSG.PNP.RESPONSE_NOT_FOUND.format(
                urn=data.response_urn,
                result=data.response_result,
                serial=data.serial_number,
            ),
        )
        logger.info(
            MSG.PNP.RESPONSE_NOT_FOUND.format(
                urn=data.response_urn,
                result=data.response_result,
                serial=data.serial_number,
            )
        )
        return render_bye(data)

    # hier prüfen ob die response zur letzten Arbeit passt (sonst fixen)
    print("DATA   >", data.response_urn)
    print("DEVICE >", device.last_work_response_urn)
    print("DATA   >", data.correlator)
    print("DEVICE >", device.correlator)

    # ok, device exists, create context
    ctx = WorkContext[WorkResponseData](nb, db, data, device)

    logger.info(
        MSG.PNP.RESPONSE_INFO.format(
            urn=data.response_urn,
            result=data.response_result,
            hostname=data.hostname,
            model=data.model_type,
            serial=data.serial_number,
            ip=data.ip_address,
        )
    )

    #
    # This call determines the needed response_handler and
    # does something with the response. like handle cdp data from 'exec' or handle logging if a device was configured
    #
    handler = get_work_response_handler(data.response_urn)

    # call handler
    if handler is not None:
        await handler(ctx)
    #
    # update device. This call also updates data like hostname if urn:device_info was returned
    #
    await update_device(db, device, data, message=f"{data.response_urn}", verbose=True)

    # device can pick up new work now!
    # Status here is waiting, since the user needs to be able to set new work
    await update_device_work_status(
        db, device, C.PnpWork.BYE, C.PnpWorkStatus.WAITING, data, verbose=True
    )

    #
    return render_bye(data)
