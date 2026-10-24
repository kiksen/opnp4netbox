from collections.abc import Mapping

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..exceptions import ChangeError, NotFoundError
from ..helper.logging_config import logger
from ..messages import MSG
from ..models import database_models as D
from ..models import flow_models as F
from ..models import work_parameter_models as WP

# Parameter, die jedem Flow-Schritt standardmäßig mitgegeben werden. Hier anpassen.
# Works ohne Eintrag (z. B. DEVICE_AUTH, TOKEN_AUTH) bekommen parameters=None.
DEFAULT_FLOW_PARAMS: dict[C.PnpWork, BaseModel] = {
    C.PnpWork.DEVICEINFO: WP.WorkDeviceInfoParameter(),
    C.PnpWork.IMAGE: WP.WorkImageParameter(),
    C.PnpWork.NETBOX_CONFIG: WP.WorkNetboxConfigParameter(
        apply_to="running", reload=True, abort_on_syntax_fault=True
    ),
    C.PnpWork.DEFAULT_CONFIG: WP.WorkDefaultConfigParameter(
        config_id=1, apply_to="running", reload=True, abort_on_syntax_fault=True
    ),
    C.PnpWork.BACKOFF: WP.WorkBackoffParameter(),
    C.PnpWork.BYE: WP.WorkByeParameter(),
    C.PnpWork.EXEC: WP.WorkExecParameter(),
    C.PnpWork.RELOAD: WP.WorkReloadParameter(save_config=False),
    C.PnpWork.TERMINATE: WP.WorkTerminateParameter(),
    C.PnpWork.FILETRANSFER: WP.WorkFileTransferParameter(),
    C.PnpWork.TOPOLOGY: WP.WorkTopologyParameter(),
    C.PnpWork.WRITE_MEM: WP.WorkWriteMemParameter(),
    C.PnpWork.WRITE_ERASE: WP.WorkWriteEraseParameter(),
    C.PnpWork.GET_RUNNING: WP.WorkGetRunningParameter(),
    C.PnpWork.SH_STACK: WP.WorkShStackParameter(),
    C.PnpWork.SH_TRUSTPOINTS: WP.WorkShTrustpointsParameter(),
    C.PnpWork.CERT_INSTALL: WP.WorkCertInstallParameter(),
    C.PnpWork.CERT_REMOVE: WP.WorkCertRemoveParameter(),
}


def parse_flow(name: str) -> C.FlowName:
    """Find a flow by name (case-insensitive)."""
    match = next((f for f in C.FlowName if f.value.lower() == name.lower()), None)
    if match is None:
        raise NotFoundError(
            MSG.FLOW.NOT_FOUND.format(
                name=name, available=[f.value for f in C.FlowName]
            )
        )
    return match


def flow_for_work(work: C.PnpWork) -> C.FlowName:
    """
    The flow a user starts for a work: the flow with the same name.
    Raises NotFoundError if there is no such flow.
    """
    try:
        return C.FlowName(work.value)
    except ValueError:
        raise NotFoundError(
            MSG.FLOW.NOT_FOUND.format(name=work.value, available=list(C.FlowName))
        )


def build_flow(
    flow: C.FlowName, parameters: Mapping[C.PnpWork, BaseModel] | None = None
) -> D.FlowRun:
    """
    Build a new (not yet stored) FlowRun from a template.
    Step parameters come from `parameters`, else from DEFAULT_FLOW_PARAMS, else None.
    Setze parameters im flow auf das richtige Work Item
    """
    run = D.FlowRun.from_template(flow)
    for entry in run.entries:
        params = (parameters or {}).get(entry.work) or DEFAULT_FLOW_PARAMS.get(
            entry.work
        )
        entry.parameters = params.model_dump(mode="json") if params else None
    return run


async def set_device_flow(
    db: AsyncSession,
    device: D.Device,
    flow: C.FlowName,
    parameters: Mapping[C.PnpWork, BaseModel] | None = None,
    force: bool = False,
    commit: bool = True,
) -> D.FlowRun:
    """
    Replace the flow of a device (the old flow and its entries are deleted).
    Raises ChangeError if the device is busy or its flow is running, unless force=True.
    commit=False lets the caller store the flow together with other device changes.
    """
    old = device.flow_run
    if not force and (
        device.work_status == C.PnpWorkStatus.WORKING
        or (old is not None and old.status == C.FlowStatus.RUNNING)
    ):
        raise ChangeError(
            MSG.FLOW.IN_PROGRESS.format(
                serial=device.serial_number,
                work=device.work,
                status=device.work_status,
                flow=old.name if old else "-",
                flow_status=old.status.value if old else "-",
            )
        )

    run = build_flow(flow, parameters)
    device.flow_run = run
    if commit:
        await db.commit()

    logger.info(MSG.FLOW.SET.format(flow=run.name, serial=device.serial_number))
    return run


async def clear_device_flow(
    db: AsyncSession, device: D.Device, commit: bool = True
) -> None:
    """Remove the flow (and its entries) from a device."""
    device.flow_run = None
    if commit:
        await db.commit()
    logger.info(MSG.FLOW.CLEARED.format(serial=device.serial_number))


async def get_device_flow(db: AsyncSession, device_id: int) -> F.FlowRun | None:
    """Load the flow of a device as API schema (None if the device has no flow)."""
    query = (
        select(D.FlowRun)
        .join(D.Device, D.Device.flow_run_id == D.FlowRun.id)
        .where(D.Device.id == device_id)
    )
    run = (await db.execute(query)).scalars().one_or_none()
    return F.FlowRun.model_validate(run) if run else None
