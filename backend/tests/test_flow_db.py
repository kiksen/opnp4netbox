"""
Tests für opnp4nb/crud/flow.py und die Flow-Logik in database_models – rein auf DB-Ebene.
"""

import pytest
from sqlalchemy import func, select

from opnp4nb import constants as C
from opnp4nb.crud import flow as crud
from opnp4nb.exceptions import ChangeError, NotFoundError
from opnp4nb.models import database_models as D
from opnp4nb.models import flow_models as FM
from opnp4nb.models import work_parameter_models as WP

pytestmark = pytest.mark.asyncio(loop_scope="session")


@pytest.fixture
async def device(db_session):
    """Creates a D.Device in the DB, yields it, removes it (and its flow) afterwards."""
    d = D.Device(
        udi="PID:FLOW-TEST,VID:V01,SN:REMOVED_SECRET_23",
        hostname="flow-host",
        serial_number="REMOVED_SECRET_23",
        model_type="FLOW-MODEL",
        ip_address="192.168.98.1",
        correlator="flow-correlator",
    )
    db_session.add(d)
    await db_session.commit()
    yield d
    try:
        await db_session.refresh(d)
        await db_session.delete(d)
        await db_session.commit()
    except Exception:
        await db_session.rollback()


async def _count(db, model) -> int:
    return (await db.execute(select(func.count()).select_from(model))).scalar_one()


# --------------------------------------------------------------------------- #
# parse_flow / build_flow                                                      #
# --------------------------------------------------------------------------- #


async def test_parse_flow_is_case_insensitive():
    assert crud.parse_flow("day0") is FM.FlowName.DAY0
    assert crud.parse_flow("Netbox_Config") is FM.FlowName.NETBOX_CONFIG


async def test_parse_flow_unknown_raises():
    with pytest.raises(NotFoundError):
        crud.parse_flow("does-not-exist")


async def test_build_flow_day0_uses_default_params():
    run = crud.build_flow(FM.FlowName.DAY0)

    assert run.name == "DAY0"
    assert [e.position for e in run.entries] == list(range(len(run.entries)))
    assert [e.work for e in run.entries] == list(FM.FLOWS[FM.FlowName.DAY0].steps)
    assert all(e.status == C.FlowStatus.PENDING for e in run.entries)
    assert run.entries[0].parameters == {"work": "DEVICEINFO"}
    # DEVICE_AUTH has no parameter class
    device_auth = next(e for e in run.entries if e.work == C.PnpWork.DEVICE_AUTH)
    assert device_auth.parameters is None
    assert run.status == C.FlowStatus.PENDING


async def test_build_flow_custom_params_override_defaults():
    custom = {
        C.PnpWork.NETBOX_CONFIG: WP.WorkNetboxConfigParameter(
            apply_to="startup", reload=False, abort_on_syntax_fault=False
        )
    }
    run = crud.build_flow(FM.FlowName.NETBOX_CONFIG, custom)

    params = run.entries[1].parameters
    assert params is not None
    assert params["apply_to"] == "startup"
    assert params["reload"] is False


# --------------------------------------------------------------------------- #
# Statuslogik (ohne DB)                                                        #
# --------------------------------------------------------------------------- #


async def test_status_logic_happy_path():
    run = crud.build_flow(FM.FlowName.DAY0)

    first = run.start_next()
    assert first is run.entries[0] and first.status == C.FlowStatus.RUNNING
    assert run.status == C.FlowStatus.RUNNING

    run.finish_current()
    assert run.current is run.entries[1]
    for _ in run.entries[1:]:
        run.start_next()
        run.finish_current()

    assert run.current is None
    assert run.status == C.FlowStatus.FINISHED


async def test_fail_current_cancels_rest():
    run = crud.build_flow(FM.FlowName.DAY0)
    run.start_next()
    run.fail_current()

    assert [e.status for e in run.entries] == [C.FlowStatus.FAILED] + [
        C.FlowStatus.CANCELLED
    ] * (len(run.entries) - 1)
    assert run.status == C.FlowStatus.FAILED
    assert run.current is None


async def test_start_next_retries_running_entry():
    run = crud.build_flow(FM.FlowName.DAY0)
    assert run.start_next() is run.entries[0]
    assert run.start_next() is run.entries[0]


async def test_finish_without_running_entry_raises():
    run = crud.build_flow(FM.FlowName.DAY0)
    with pytest.raises(RuntimeError):
        run.finish_current()


async def test_running_returns_only_the_running_entry():
    run = crud.build_flow(FM.FlowName.DAY0)
    assert run.running is None

    run.start_next()
    assert run.running is run.entries[0]

    run.finish_current()
    assert run.running is None  # status is RUNNING, but no entry is running
    assert run.status == C.FlowStatus.RUNNING


async def test_append_adds_entry_at_the_end():
    run = crud.build_flow(FM.FlowName.DEVICEINFO)
    entry = run.append(C.PnpWork.BYE)

    assert entry.position == 1
    assert run.entries[-1] is entry
    assert entry.status == C.FlowStatus.PENDING


# --------------------------------------------------------------------------- #
# DB                                                                           #
# --------------------------------------------------------------------------- #


async def test_set_device_flow_persists_and_get_device_flow(db_session, device):
    await crud.set_device_flow(db_session, device, FM.FlowName.DAY0)

    schema = await crud.get_device_flow(db_session, device.id)
    assert schema is not None
    assert schema.name == "DAY0"
    assert schema.status == C.FlowStatus.PENDING
    assert [e.work for e in schema.entries] == list(FM.FLOWS[FM.FlowName.DAY0].steps)
    assert schema.entries[0].parameters is not None
    assert schema.entries[0].parameters.work == C.PnpWork.DEVICEINFO


async def test_get_device_flow_none_without_flow(db_session, device):
    assert await crud.get_device_flow(db_session, device.id) is None


async def test_set_device_flow_replaces_old_flow(db_session, device):
    await crud.set_device_flow(db_session, device, FM.FlowName.DAY0)
    runs_before = await _count(db_session, D.FlowRun)
    entries_before = await _count(db_session, D.FlowEntry)

    await crud.set_device_flow(db_session, device, FM.FlowName.IMAGE)

    assert await _count(db_session, D.FlowRun) == runs_before
    # the old DAY0 entries are gone, the IMAGE entries are there
    day0_steps = len(FM.FLOWS[FM.FlowName.DAY0].steps)
    image_steps = len(FM.FLOWS[FM.FlowName.IMAGE].steps)
    assert (
        await _count(db_session, D.FlowEntry)
        == entries_before - day0_steps + image_steps
    )
    assert device.flow_run is not None and device.flow_run.name == "IMAGE"


async def test_set_device_flow_blocked_while_running(db_session, device):
    run = await crud.set_device_flow(db_session, device, FM.FlowName.DAY0)
    run.start_next()
    await db_session.commit()

    with pytest.raises(ChangeError):
        await crud.set_device_flow(db_session, device, FM.FlowName.IMAGE)

    forced = await crud.set_device_flow(
        db_session, device, FM.FlowName.IMAGE, force=True
    )
    assert forced.name == "IMAGE"


async def test_set_device_flow_blocked_while_device_working(db_session, device):
    await crud.set_device_flow(db_session, device, FM.FlowName.RELOAD)
    device.flow_run.start_next()
    await db_session.commit()
    assert device.work_status == C.PnpWorkStatus.WORKING
    with pytest.raises(ChangeError):
        await crud.set_device_flow(db_session, device, FM.FlowName.DAY0)


async def test_clear_device_flow_removes_entries(db_session, device):
    await crud.set_device_flow(db_session, device, FM.FlowName.DAY0)
    runs_before = await _count(db_session, D.FlowRun)
    entries_before = await _count(db_session, D.FlowEntry)

    await crud.clear_device_flow(db_session, device)

    assert device.flow_run is None
    assert await _count(db_session, D.FlowRun) == runs_before - 1
    day0_steps = len(FM.FLOWS[FM.FlowName.DAY0].steps)
    assert await _count(db_session, D.FlowEntry) == entries_before - day0_steps


async def test_delete_device_removes_flow(db_session, device):
    await crud.set_device_flow(db_session, device, FM.FlowName.DAY0)
    runs_before = await _count(db_session, D.FlowRun)
    entries_before = await _count(db_session, D.FlowEntry)

    await db_session.delete(device)
    await db_session.commit()

    assert await _count(db_session, D.FlowRun) == runs_before - 1
    day0_steps = len(FM.FLOWS[FM.FlowName.DAY0].steps)
    assert await _count(db_session, D.FlowEntry) == entries_before - day0_steps


async def test_status_changes_are_persisted(db_session, device):
    run = await crud.set_device_flow(db_session, device, FM.FlowName.DAY0)
    run.start_next()
    run.finish_current()
    run.start_next()
    await db_session.commit()

    schema = await crud.get_device_flow(db_session, device.id)
    assert schema is not None
    assert [e.status for e in schema.entries] == [
        C.FlowStatus.FINISHED,
        C.FlowStatus.RUNNING,
    ] + [C.FlowStatus.PENDING] * (len(schema.entries) - 2)
    assert schema.status == C.FlowStatus.RUNNING


# --------------------------------------------------------------------------- #
# FLOWS registry                                                               #
# --------------------------------------------------------------------------- #


async def test_every_flow_name_has_a_definition():
    assert set(FM.FLOWS) == set(FM.FlowName)


async def test_flow_steps_are_known_works():
    for name, flow in FM.FLOWS.items():
        assert flow.steps, name
        assert all(isinstance(w, C.PnpWork) for w in flow.steps), name
