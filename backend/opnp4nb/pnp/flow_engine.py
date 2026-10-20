"""
Connects the flow runs (crud/flow.py) with the pnp protocol:

    WORK-REQUEST  -> next_work():     current step of the run or BYE
    WORK-RESPONSE -> complete_step(): result of the step, move on - the answer is always BYE

The next step is never sent with the BYE, the device gets it with its next work-request.
"""

from datetime import datetime, timezone

from fastapi import Response

from .. import constants as C
from ..crud import device_log as devlog
from ..crud import flow as F
from ..exceptions import NotFoundError, WrongValueError
from ..messages import MSG
from ..models.pnp_models import PnpResponseT, PnpWorkRequest
from ..models.work_pnp_context import WorkContext
from .work_rendering import render_jinja_template, render_work


def _touch(ctx: WorkContext[PnpWorkRequest] | WorkContext[PnpResponseT]) -> None:
    ctx.device.last_seen = datetime.now(timezone.utc)
    ctx.device.ip_address = ctx.data.ip_address


async def start_onboarding(ctx: WorkContext[PnpWorkRequest]) -> None:
    """
    New device: start the default ZERO_DAY flow. Without a default template the
    device gets at least DEVICEINFO (old behaviour).
    """
    try:
        await F.start_default(
            ctx.db, ctx.device, C.FlowKind.ZERO_DAY, C.PNP_SERVICE_USER
        )
    except (NotFoundError, WrongValueError) as e:
        await devlog.add_log_device_id(
            ctx.db, ctx.device.id, str(e), C.PNP_SERVICE_USER, level="warn"
        )
        await F.start_single_work(
            ctx.db, ctx.device, {"work": C.PnpWork.DEVICEINFO}, C.PNP_SERVICE_USER
        )


async def _lost_response(ctx: WorkContext[PnpWorkRequest], run) -> None:
    """
    The pnp agent asks for work only after it got a BYE, a step which is still
    WORKING never got its work-response. After a RELOAD that is expected.
    """
    step = F.current_step(run)
    assert step is not None
    work = step["parameters"]["work"]

    if work == C.PnpWork.RELOAD:
        await F.finish_current_step(
            ctx.db, ctx.device, run, True, MSG.FLOW.LOG_RELOADED
        )
    else:
        await F.finish_current_step(
            ctx.db, ctx.device, run, False, MSG.FLOW.LOG_STEP_LOST.format(work=work)
        )


async def next_work(ctx: WorkContext[PnpWorkRequest]) -> Response:
    _touch(ctx)

    run = await F.get_active_run(ctx.db, ctx.device.id)

    if run is not None:
        step = F.current_step(run)
        if step is not None and step["status"] == C.FlowStepStatus.WORKING:
            await _lost_response(ctx, run)
            run = await F.get_active_run(ctx.db, ctx.device.id)

    if run is not None:
        step = F.current_step(run)
        assert step is not None
        work = C.PnpWork(step["parameters"]["work"])

        if F.ready_for_work(ctx.device, work):
            # the response has to come back with this correlator
            ctx.device.correlator = ctx.data.correlator
            await F.mark_current_working(ctx.db, ctx.device, run)
            return await render_work(ctx)

    # nothing to do (or waiting until the device exists in netbox)
    F.project_to_device(ctx.device, run)
    await ctx.db.commit()
    return await render_jinja_template(C.PnpWork.BYE, ctx.data.get_pnp_info)


async def complete_step(ctx: WorkContext[PnpResponseT]) -> None:
    """
    Called after the response handler. ctx.recovered=True: the handler inserted steps
    which fix the error, the run goes on even if the step has on_error ABORT.
    """
    _touch(ctx)

    run = await F.get_active_run(ctx.db, ctx.device.id)
    step = F.current_step(run) if run else None

    if run is None or step is None or step["status"] != C.FlowStepStatus.WORKING:
        # response without a step (aborted run, unexpected response) -> nothing to continue
        F.project_to_device(ctx.device, run)
        await ctx.db.commit()
        return

    expected = ctx.device.correlator or ""
    got = ctx.data.correlator or ""
    if expected and got and expected != got:
        await devlog.add_log_device_id(
            ctx.db,
            ctx.device.id,
            MSG.FLOW.LOG_CORRELATOR.format(got=got, expected=expected),
            C.PNP_SERVICE_USER,
            level="warn",
        )
        await ctx.db.commit()
        return

    await F.finish_current_step(
        ctx.db,
        ctx.device,
        run,
        ctx.data.success,
        ctx.data.response_result,
        recovered=ctx.recovered,
    )
