"""
Flow templates and flow runs.

Every work a device executes runs as a flow (a single work is a flow with one step).
The run is the source of truth, device.work / work_status / work_parameters are only
a projection of the current step - the renderers, the download router and the
response handlers keep reading them.

The pnp side (work-request / work-response) is in pnp/flow_engine.py.
"""

from datetime import datetime, timezone
from typing import Any

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy import update as sa_update
from sqlalchemy.ext.asyncio import AsyncSession

from .. import constants as C
from ..config import config
from ..crud import base as B
from ..crud import device_log as devlog
from ..exceptions import AlreadyExistsError, ChangeError, NotFoundError, WrongValueError
from ..helper.logging_config import logger
from ..messages import MSG
from ..models import database_models as D
from ..models import pydantic_models as P

_work_parameters: TypeAdapter[P.WorkParameters] = TypeAdapter(P.WorkParameters)


#
# Templates
#


async def get_all_templates(db: AsyncSession) -> list[P.FlowTemplate]:
    query = select(D.FlowTemplate).order_by(D.FlowTemplate.kind, D.FlowTemplate.name)
    result = await db.execute(query)
    return [P.FlowTemplate.model_validate(t) for t in result.scalars().all()]


async def get_template_db(db: AsyncSession, id: int) -> D.FlowTemplate:
    query = select(D.FlowTemplate).where(D.FlowTemplate.id == id)
    result = await db.execute(query)
    template = result.scalars().one_or_none()

    if not template:
        raise NotFoundError(MSG.FLOW.TEMPLATE_NOT_FOUND.format(id=id))

    return template


async def get_template_by_name(db: AsyncSession, name: str) -> D.FlowTemplate | None:
    query = select(D.FlowTemplate).where(D.FlowTemplate.name == name)
    result = await db.execute(query)
    return result.scalars().one_or_none()


async def get_default_template(
    db: AsyncSession, kind: C.FlowKind
) -> D.FlowTemplate | None:
    query = select(D.FlowTemplate).where(
        D.FlowTemplate.kind == kind, D.FlowTemplate.is_default.is_(True)
    )
    result = await db.execute(query)
    return result.scalars().first()


async def get_single_template(
    db: AsyncSession, work: C.PnpWork
) -> D.FlowTemplate | None:
    """
    SINGLE template whose only step runs `work` (seeded for every PnpWork).
    """
    query = select(D.FlowTemplate).where(D.FlowTemplate.kind == C.FlowKind.SINGLE)
    result = await db.execute(query)
    for template in result.scalars().all():
        if template.steps and template.steps[0]["parameters"].get("work") == work:
            return template
    return None


async def _clear_other_defaults(
    db: AsyncSession, kind: C.FlowKind, keep_id: int | None
) -> None:
    """
    At most one default template per kind.
    """
    stmt = (
        sa_update(D.FlowTemplate)
        .where(D.FlowTemplate.kind == kind, D.FlowTemplate.is_default.is_(True))
        .values(is_default=False)
    )
    if keep_id is not None:
        stmt = stmt.where(D.FlowTemplate.id != keep_id)
    await db.execute(stmt)


def _template_values(new: P.NewFlowTemplate) -> dict[str, Any]:
    return {
        "name": new.name,
        "description": new.description,
        "kind": new.kind,
        "is_default": new.is_default,
        "state_on_start": new.state_on_start,
        "state_on_success": new.state_on_success,
        "steps": [step.model_dump(mode="json") for step in new.steps],
    }


async def create_template(db: AsyncSession, new: P.NewFlowTemplate) -> D.FlowTemplate:
    if await get_template_by_name(db, new.name):
        raise AlreadyExistsError(MSG.FLOW.TEMPLATE_ALREADY_EXISTS.format(name=new.name))

    if new.is_default:
        await _clear_other_defaults(db, new.kind, None)

    template = D.FlowTemplate(**_template_values(new))
    db.add(template)
    await db.commit()
    await db.refresh(template)
    return template


async def update_template(
    db: AsyncSession, template: D.FlowTemplate, new: P.NewFlowTemplate
) -> D.FlowTemplate:
    other = await get_template_by_name(db, new.name)
    if other and other.id != template.id:
        raise AlreadyExistsError(MSG.FLOW.TEMPLATE_ALREADY_EXISTS.format(name=new.name))

    if new.is_default:
        await _clear_other_defaults(db, new.kind, template.id)

    for key, value in _template_values(new).items():
        setattr(template, key, value)

    await db.commit()
    await db.refresh(template)
    return template


async def delete_template(db: AsyncSession, template: D.FlowTemplate) -> None:
    # runs keep their copy of the steps, template_id is set to NULL by the FK
    await db.delete(template)
    await db.commit()


async def create_template_if_needed(
    db: AsyncSession, new: P.NewFlowTemplate
) -> D.FlowTemplate:
    """
    Used by seed_defaults: never overwrites a template an admin may have changed.
    A seeded default is only set if there is no default of that kind yet.
    """
    template = await get_template_by_name(db, new.name)
    if template:
        return template

    if new.is_default and await get_default_template(db, new.kind):
        new = new.model_copy(update={"is_default": False})

    return await create_template(db, new)


#
# Runs - queries
#


async def get_active_run(db: AsyncSession, device_id: int) -> D.FlowRun | None:
    query = select(D.FlowRun).where(
        D.FlowRun.device_id == device_id,
        D.FlowRun.status == C.FlowRunStatus.RUNNING,
    )
    result = await db.execute(query)
    return result.scalars().first()


async def get_runs(
    db: AsyncSession, device_id: int, limit: int = 20
) -> list[P.FlowRun]:
    query = (
        select(D.FlowRun)
        .where(D.FlowRun.device_id == device_id)
        .order_by(D.FlowRun.started_at.desc(), D.FlowRun.id.desc())
        .limit(limit)
    )
    result = await db.execute(query)
    return [P.FlowRun.model_validate(run) for run in result.scalars().all()]


def summary(run: D.FlowRun) -> P.FlowRunSummary:
    step = current_step(run)
    return P.FlowRunSummary(
        id=run.id,
        name=run.name,
        kind=run.kind,
        status=run.status,
        current_index=run.current_index,
        total=len(run.steps),
        current_work=step["parameters"]["work"] if step else None,
        current_status=step["status"] if step else None,
    )


async def with_active_flow(db: AsyncSession, devices: list[P.Device]) -> list[P.Device]:
    """
    Adds the summary of the running flow to each device (one query for all devices).
    """
    if not devices:
        return devices

    query = select(D.FlowRun).where(
        D.FlowRun.device_id.in_([d.id for d in devices]),
        D.FlowRun.status == C.FlowRunStatus.RUNNING,
    )
    result = await db.execute(query)
    runs = {run.device_id: run for run in result.scalars().all()}

    return [
        d.model_copy(update={"active_flow": summary(runs[d.id])}) if d.id in runs else d
        for d in devices
    ]


async def device_out(db: AsyncSession, device: D.Device) -> P.Device:
    return (await with_active_flow(db, [P.Device.model_validate(device)]))[0]


#
# Runs - steps
#


def current_step(run: D.FlowRun) -> dict[str, Any] | None:
    if 0 <= run.current_index < len(run.steps):
        return run.steps[run.current_index]
    return None


def _set_steps(run: D.FlowRun, steps: list[dict[str, Any]]) -> None:
    # JSON columns don't track in place changes -> always assign a new list
    run.steps = steps


def _update_current_step(run: D.FlowRun, **values: Any) -> None:
    steps = [dict(step) for step in run.steps]
    steps[run.current_index].update(values)
    _set_steps(run, steps)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_run_steps(
    template_steps: list[dict[str, Any]],
    inputs: dict[str, dict[str, Any]] | None = None,
    validate: bool = True,
    inserted_by: str = C.FLOW_STEP_INSERTED_BY_TEMPLATE,
) -> list[dict[str, Any]]:
    """
    Copies the template steps, merges the user inputs (only fields listed in
    user_input) and validates every step with P.WorkParameters.
    """
    inputs = inputs or {}
    step_ids = {step["id"] for step in template_steps}
    for step_id in inputs:
        if step_id not in step_ids:
            raise WrongValueError(MSG.FLOW.INVALID_INPUT_STEP.format(step=step_id))

    steps: list[dict[str, Any]] = []
    for template_step in template_steps:
        step = P.FlowStep.model_validate(template_step)
        parameters = dict(step.parameters)

        for field, value in inputs.get(step.id, {}).items():
            if field not in step.user_input:
                raise WrongValueError(
                    MSG.FLOW.INVALID_INPUT_FIELD.format(
                        step=step.id, field=field, allowed=step.user_input
                    )
                )
            parameters[field] = value

        if validate:
            try:
                parameters = _work_parameters.validate_python(parameters).model_dump(
                    mode="json"
                )
            except ValidationError as e:
                raise WrongValueError(
                    MSG.FLOW.INVALID_STEP.format(step=step.id, error=e.errors())
                )

        run_step = P.FlowRunStep(
            id=step.id,
            parameters=parameters,
            on_error=step.on_error,
            user_input=step.user_input,
            inserted_by=inserted_by,
        )
        steps.append(run_step.model_dump(mode="json"))

    return steps


def project_to_device(device: D.Device, run: D.FlowRun | None) -> None:
    """
    Writes the current step of the run into the device work slot.
    No run (or a finished one) -> BYE.
    """
    step = current_step(run) if run and run.status == C.FlowRunStatus.RUNNING else None

    if step is None:
        device.work = C.PnpWork.BYE
        device.work_parameters = None
        device.work_status = C.PnpWorkStatus.WAITING
        return

    device.work = C.PnpWork(step["parameters"]["work"])
    device.work_parameters = step["parameters"]
    device.work_status = (
        C.PnpWorkStatus.WORKING
        if step["status"] == C.FlowStepStatus.WORKING
        else C.PnpWorkStatus.WAITING
    )


async def set_lifecycle_state(
    db: AsyncSession, device: D.Device, state: C.LifecycleState | None
) -> None:
    if state is None or device.lifecycle_state == state:
        return

    before = device.lifecycle_state
    device.lifecycle_state = state
    await devlog.add_log_device_id(
        db,
        device.id,
        MSG.FLOW.LOG_STATE.format(before=before, after=state),
        preferred_username=C.PNP_SERVICE_USER,
    )


#
# Runs - start / abort / insert
#


def _replaceable(run: D.FlowRun) -> bool:
    """
    A SINGLE run which wasn't picked up yet can be replaced by new work (like the
    old "set work" which simply overwrote a waiting work).
    """
    step = current_step(run)
    return (
        run.kind == C.FlowKind.SINGLE
        and step is not None
        and step["status"] == C.FlowStepStatus.PENDING
    )


async def _check_can_start(db: AsyncSession, device: D.Device) -> D.FlowRun | None:
    """
    Returns a run which has to be replaced, raises if a run blocks the start.
    """
    if device.work_status == C.PnpWorkStatus.WORKING:
        raise ChangeError(MSG.FLOW.STEP_IN_PROGRESS.format(work=device.work))

    run = await get_active_run(db, device.id)
    if run is None or _replaceable(run):
        return run

    raise ChangeError(
        MSG.FLOW.RUN_IN_PROGRESS.format(
            name=run.name, index=run.current_index + 1, total=len(run.steps)
        )
    )


def _close_run(run: D.FlowRun, status: C.FlowRunStatus) -> None:
    """
    Finishes a run, steps which were never executed are SKIPPED.
    """
    steps = [dict(step) for step in run.steps]
    for step in steps:
        if step["status"] in (C.FlowStepStatus.PENDING, C.FlowStepStatus.WORKING):
            step["status"] = C.FlowStepStatus.SKIPPED
    _set_steps(run, steps)
    run.status = status
    run.finished_at = datetime.now(timezone.utc)


async def start_run(
    db: AsyncSession,
    device: D.Device,
    name: str,
    kind: C.FlowKind,
    steps: list[dict[str, Any]],
    started_by: str,
    template_id: int | None = None,
    state_on_start: C.LifecycleState | None = None,
    state_on_success: C.LifecycleState | None = None,
) -> D.FlowRun:
    """
    Creates a run from already built steps (see build_run_steps).
    """
    old = await _check_can_start(db, device)
    if old is not None:
        _close_run(old, C.FlowRunStatus.ABORTED)

    run = D.FlowRun(
        device_id=device.id,
        template_id=template_id,
        name=name,
        kind=kind,
        state_on_success=state_on_success,
        steps=steps,
        current_index=0,
        status=C.FlowRunStatus.RUNNING,
        started_by=started_by,
    )
    db.add(run)
    project_to_device(device, run)
    await db.commit()

    await devlog.add_log_device_id(
        db,
        device.id,
        MSG.FLOW.LOG_STARTED.format(name=name, user=started_by, total=len(steps)),
        preferred_username=started_by,
    )
    await set_lifecycle_state(db, device, state_on_start)
    await db.commit()

    return run


async def start_template(
    db: AsyncSession,
    device: D.Device,
    template: D.FlowTemplate,
    started_by: str,
    inputs: dict[str, dict[str, Any]] | None = None,
) -> D.FlowRun:
    steps = build_run_steps(template.steps, inputs)
    return await start_run(
        db,
        device,
        template.name,
        template.kind,
        steps,
        started_by,
        template_id=template.id,
        state_on_start=template.state_on_start,
        state_on_success=template.state_on_success,
    )


async def start_default(
    db: AsyncSession, device: D.Device, kind: C.FlowKind, started_by: str
) -> D.FlowRun:
    template = await get_default_template(db, kind)
    if template is None:
        raise NotFoundError(MSG.FLOW.NO_DEFAULT_TEMPLATE.format(kind=kind))
    return await start_template(db, device, template, started_by)


async def start_single_work(
    db: AsyncSession,
    device: D.Device,
    parameters: dict[str, Any],
    started_by: str,
    validate: bool = True,
) -> D.FlowRun:
    """
    "set work": runs one work as SINGLE flow. validate=False keeps the old
    PATCH /device/{id}/work/{work} behaviour (work without parameters, the
    renderers fall back to their defaults).
    """
    work = C.PnpWork(parameters["work"])
    template = await get_single_template(db, work)
    steps = build_run_steps(
        [{"id": work.value.lower(), "parameters": parameters}], validate=validate
    )
    return await start_run(
        db,
        device,
        template.name if template else work.value,
        C.FlowKind.SINGLE,
        steps,
        started_by,
        template_id=template.id if template else None,
    )


async def abort_run(
    db: AsyncSession, device: D.Device, started_by: str, raise_if_none: bool = True
) -> D.FlowRun | None:
    run = await get_active_run(db, device.id)
    if run is None:
        if raise_if_none:
            raise NotFoundError(MSG.FLOW.RUN_NOT_FOUND.format(device=device.hostname))
        project_to_device(device, None)
        await db.commit()
        return None

    index, total = run.current_index + 1, len(run.steps)
    _close_run(run, C.FlowRunStatus.ABORTED)
    project_to_device(device, None)
    await db.commit()

    await devlog.add_log_device_id(
        db,
        device.id,
        MSG.FLOW.LOG_ABORTED.format(
            name=run.name, user=started_by, index=index, total=total
        ),
        preferred_username=started_by,
    )
    return run


async def insert_steps(
    db: AsyncSession,
    device: D.Device,
    parameters: list[dict[str, Any]],
    inserted_by: str,
    at_end: bool = False,
    on_error: C.FlowOnError = C.FlowOnError.ABORT,
) -> bool:
    """
    The only way to change a run at runtime: handlers insert steps behind the
    current step (or at the end). Returns False if no run is active.
    """
    run = await get_active_run(db, device.id)
    if run is None:
        return False

    offset = len(run.steps)
    new_steps = build_run_steps(
        [
            {
                "id": f"{inserted_by}-{offset + i}",
                "parameters": p,
                "on_error": on_error,
            }
            for i, p in enumerate(parameters)
        ],
        inserted_by=inserted_by,
    )

    steps = list(run.steps)
    position = len(steps) if at_end else run.current_index + 1
    steps[position:position] = new_steps
    _set_steps(run, steps)
    await db.commit()

    await devlog.add_log_device_id(
        db,
        device.id,
        MSG.FLOW.LOG_STEPS_INSERTED.format(
            name=run.name,
            by=inserted_by,
            works=", ".join(p["work"] for p in parameters),
        ),
        preferred_username=C.PNP_SERVICE_USER,
    )
    return True


#
# Runs - progress (called by pnp/flow_engine.py)
#


def ready_for_work(device: D.Device, work: C.PnpWork) -> bool:
    """
    A device can receive a work if it exists in netbox or the work can be executed without netbox.
    """
    return device.exists_in_netbox or work in C.PnpWorkWithoutNetbox


async def mark_current_working(
    db: AsyncSession, device: D.Device, run: D.FlowRun
) -> None:
    _update_current_step(run, status=C.FlowStepStatus.WORKING, started_at=_now())
    project_to_device(device, run)
    await db.commit()

    step = current_step(run)
    assert step is not None
    await devlog.add_log_device_id(
        db,
        device.id,
        MSG.FLOW.LOG_STEP_SENT.format(
            name=run.name,
            index=run.current_index + 1,
            total=len(run.steps),
            work=step["parameters"]["work"],
        ),
        preferred_username=C.PNP_SERVICE_USER,
    )


async def finish_current_step(
    db: AsyncSession,
    device: D.Device,
    run: D.FlowRun,
    success: bool,
    result: str,
    recovered: bool = False,
) -> None:
    """
    Sets the result of the current step and moves on:
    * success / on_error CONTINUE / recovered (a handler inserted a fix) -> next step
    * on_error ABORT -> run FAILED, lifecycle ERROR for lifecycle flows
    * last step -> run DONE, lifecycle state_on_success, auto claim after onboarding
    """
    step = current_step(run)
    assert step is not None
    work = step["parameters"]["work"]
    index, total = run.current_index + 1, len(run.steps)

    _update_current_step(
        run,
        status=C.FlowStepStatus.DONE if success else C.FlowStepStatus.FAILED,
        result=(result or "")[:255],
        finished_at=_now(),
    )

    if not success:
        await devlog.add_log_device_id(
            db,
            device.id,
            MSG.FLOW.LOG_STEP_FAILED.format(
                name=run.name, index=index, total=total, work=work, result=result
            ),
            preferred_username=C.PNP_SERVICE_USER,
            level="warn",
        )

    if not success and not recovered and step["on_error"] == C.FlowOnError.ABORT:
        _close_run(run, C.FlowRunStatus.FAILED)
        project_to_device(device, None)
        await db.commit()
        await devlog.add_log_device_id(
            db,
            device.id,
            MSG.FLOW.LOG_FAILED.format(
                name=run.name, index=index, total=total, work=work
            ),
            preferred_username=C.PNP_SERVICE_USER,
            level="warn",
        )
        # only flows which move the lifecycle (onboarding / deploy) mark the device
        if run.state_on_success is not None:
            await set_lifecycle_state(db, device, C.LifecycleState.ERROR)
            await db.commit()
        return

    run.current_index += 1

    if run.current_index < len(run.steps):
        project_to_device(device, run)
        await db.commit()
        return

    run.status = C.FlowRunStatus.DONE
    run.finished_at = datetime.now(timezone.utc)
    project_to_device(device, None)
    await db.commit()
    await devlog.add_log_device_id(
        db,
        device.id,
        MSG.FLOW.LOG_DONE.format(name=run.name),
        preferred_username=C.PNP_SERVICE_USER,
    )
    await set_lifecycle_state(db, device, run.state_on_success)
    await db.commit()

    if run.kind == C.FlowKind.ZERO_DAY:
        await auto_claim(db, device)


#
# Claim
#


def auto_claim_wanted(device: D.Device) -> bool:
    mode = C.AutoClaim(config.AUTO_CLAIM)
    return mode == C.AutoClaim.ALL or (
        mode == C.AutoClaim.PREPARED and device.prepared_in_netbox
    )


async def auto_claim(db: AsyncSession, device: D.Device) -> D.FlowRun | None:
    if not auto_claim_wanted(device):
        await devlog.add_log_device_id(
            db,
            device.id,
            MSG.FLOW.LOG_NO_AUTO_CLAIM.format(
                mode=config.AUTO_CLAIM, prepared=device.prepared_in_netbox
            ),
            preferred_username=C.PNP_SERVICE_USER,
        )
        return None

    await devlog.add_log_device_id(
        db,
        device.id,
        MSG.FLOW.LOG_AUTO_CLAIM.format(mode=config.AUTO_CLAIM),
        preferred_username=C.PNP_SERVICE_USER,
    )
    try:
        return await claim(db, device, C.PNP_SERVICE_USER)
    except (NotFoundError, ChangeError, WrongValueError) as e:
        logger.warning(f"auto claim of {device.serial_number} failed: {e}")
        await devlog.add_log_device_id(
            db, device.id, str(e), preferred_username=C.PNP_SERVICE_USER, level="warn"
        )
        return None


def check_claimable(device: D.Device) -> None:
    if device.lifecycle_state not in C.CLAIMABLE_STATES:
        raise ChangeError(
            MSG.FLOW.NOT_CLAIMABLE.format(
                state=device.lifecycle_state,
                states=[s.value for s in C.CLAIMABLE_STATES],
            )
        )


async def claim(db: AsyncSession, device: D.Device, started_by: str) -> D.FlowRun:
    """
    Starts the default N_DAY (deploy) flow.
    """
    check_claimable(device)
    return await start_default(db, device, C.FlowKind.N_DAY, started_by)


#
# Permissions
#


def step_works(steps: list[dict[str, Any]]) -> list[C.PnpWork]:
    return [C.PnpWork(step["parameters"]["work"]) for step in steps]


async def require_works(db: AsyncSession, user: D.User, works: list[C.PnpWork]) -> None:
    """
    The user needs the permission for every work of the flow.
    """
    for work in dict.fromkeys(works):
        B.require_work(await B.get_work(db, work), user)
