"""
Tests für opnp4nb/crud/device.py – rein auf DB-Ebene, kein FastAPI-Client.
"""

import pytest
from sqlalchemy import select

from opnp4nb import constants as C
from opnp4nb.crud import device as crud
from opnp4nb.crud import device_log as devlog
from opnp4nb.crud import flow as crud_flow
from opnp4nb.exceptions import ChangeError
from opnp4nb.helper.udi_parser import parse_udi
from opnp4nb.models import database_models as D
from opnp4nb.models import flow_models as FM

pytestmark = pytest.mark.asyncio(loop_scope="session")

# --------------------------------------------------------------------------- #
# Mock-Klassen                                                                 #
# --------------------------------------------------------------------------- #

TEST_UDI = "PID:TEST-MOCK-1,VID:V01,SN:REMOVED_SECRET_41"


class MockWorkData:
    """Minimal-Mock für WorkBaseData (ip_address, correlator, udi)."""

    def __init__(self, udi=TEST_UDI, ip_address="10.0.0.1", correlator="corr-mock-001"):
        self.udi = udi
        self.ip_address = ip_address
        self.correlator = correlator


class MockWorkRequestData(MockWorkData):
    """Ergänzt create_device() – needed for create_or_update_device."""

    def create_device(self) -> D.Device:
        d = D.Device()
        d.udi = self.udi
        d.serial_number = parse_udi(self.udi, "serial_number")
        d.ip_address = self.ip_address
        d.correlator = self.correlator
        return d


# --------------------------------------------------------------------------- #
# Fixtures                                                                     #
# --------------------------------------------------------------------------- #

FIXTURE_UDI = "PID:FIXTURE-MODEL,VID:V01,SN:REMOVED_SECRET_17"


@pytest.fixture
async def device(db_session):
    """Creates a D.Device in the DB, yields it, removes it afterwards."""
    d = D.Device(
        udi=FIXTURE_UDI,
        hostname="fixture-host",
        serial_number="REMOVED_SECRET_17",
        model_type="FIXTURE-MODEL",
        ip_address="192.168.99.1",
        correlator="fixture-correlator",
    )
    db_session.add(d)
    await db_session.commit()
    yield d
    # Cleanup – device may already be deleted (test_delete_device_removes_logs)
    try:
        await db_session.refresh(d)
        await db_session.delete(d)
        await db_session.commit()
    except Exception:
        await db_session.rollback()


@pytest.fixture
async def site(db_session):
    """Reads the 'dahn' site that setup_db creates."""
    q = select(D.Site).where(D.Site.slug == "dahn")
    return (await db_session.execute(q)).scalars().one()


@pytest.fixture
async def admin_user(db_session):
    """Reads the admin test-user that setup_db creates."""
    q = select(D.User).where(D.User.preferred_username == "Max.Adminmann@max.de")
    return (await db_session.execute(q)).scalars().one()


# --------------------------------------------------------------------------- #
# Tests                                                                        #
# --------------------------------------------------------------------------- #


async def test_add_and_find_device(db_session):
    """add_device → exists_device + exists_device_byUUID"""
    udi = "PID:TEST-ADD,VID:V01,SN:REMOVED_SECRET_5"
    d = D.Device(
        udi=udi,
        serial_number="REMOVED_SECRET_5",
        model_type="TEST-ADD",
        ip_address="10.1.1.1",
        correlator="add-correlator",
    )
    added = await crud.add_device(db_session, d)
    try:
        found = await crud.exists_device(db_session, "REMOVED_SECRET_5")
        assert found is not None
        assert found.udi == udi

        found_uuid = await crud.exists_device_byUUID(db_session, added.uuid)
        assert found_uuid is not None
        assert found_uuid.uuid == added.uuid
    finally:
        await db_session.delete(added)
        await db_session.commit()


async def test_not_found_raises(db_session):
    """exists_device returns None for an unknown serial"""
    assert await crud.exists_device(db_session, "NOBODY") is None


async def test_create_device_if_needed(db_session):
    """Idempotenz: zweiter Aufruf gibt selbes Device zurück, kein Duplikat."""
    udi = "PID:IDEM-MODEL,VID:V01,SN:REMOVED_SECRET_39"
    d1 = D.Device(
        udi=udi,
        serial_number="REMOVED_SECRET_39",
        model_type="IDEM-MODEL",
        ip_address="10.2.2.2",
        correlator="idem-corr",
    )
    first = await crud.create_device_if_needed(db_session, d1)
    try:
        d2 = D.Device(
            udi=udi,  # same UDI → should return existing
            serial_number="REMOVED_SECRET_39",
            model_type="IDEM-MODEL",
            ip_address="10.2.2.3",
            correlator="idem-corr-2",
        )
        second = await crud.create_device_if_needed(db_session, d2)
        assert first.id == second.id  # same row, no duplicate
    finally:
        await db_session.delete(first)
        await db_session.commit()


async def test_create_or_update_device(db_session):
    """Neu anlegen; zweiter Aufruf mit neuer IP → ip_address aktualisiert."""
    udi = "PID:COUD-MODEL,VID:V01,SN:REMOVED_SECRET_7"
    mock = MockWorkRequestData(udi=udi, ip_address="10.3.3.1")
    created = await crud.create_or_update_device(db_session, mock)
    try:
        assert created.udi == udi
        assert created.ip_address == "10.3.3.1"

        mock2 = MockWorkRequestData(udi=udi, ip_address="10.3.3.99")
        updated = await crud.create_or_update_device(db_session, mock2)
        assert updated.id == created.id
        assert updated.ip_address == "10.3.3.99"
    finally:
        await db_session.refresh(created)
        await db_session.delete(created)
        await db_session.commit()


async def test_update_device_fields(device, db_session):
    """update_device schreibt ip_address, correlator, last_seen."""
    old_last_seen = device.last_seen
    mock = MockWorkData(
        udi=FIXTURE_UDI, ip_address="10.99.99.99", correlator="new-corr"
    )
    await crud.update_device(db_session, device, mock)

    assert device.ip_address == "10.99.99.99"
    assert device.correlator == "new-corr"
    assert device.last_seen >= old_last_seen


async def test_touch_device(device, db_session):
    """touch_device setzt ip_address, correlator und last_seen."""
    before = device.last_seen
    await crud.touch_device(db_session, device, "10.0.0.10", "ws-corr")
    assert device.ip_address == "10.0.0.10"
    assert device.correlator == "ws-corr"
    assert device.last_seen >= before


async def test_device_work_follows_flow(device, db_session):
    """work/work_status werden aus dem Flow abgeleitet."""
    assert device.work == C.PnpWork.BYE
    assert device.work_status == C.PnpWorkStatus.WAITING
    assert device.work_parameters is None

    await crud_flow.set_device_flow(db_session, device, FM.FlowName.RELOAD)
    assert device.work == C.PnpWork.RELOAD
    assert device.work_status == C.PnpWorkStatus.WAITING

    device.flow_run.start_next()
    assert device.work == C.PnpWork.RELOAD
    assert device.work_status == C.PnpWorkStatus.WORKING
    assert device.work_parameters is not None

    device.flow_run.finish_current()
    assert device.work == C.PnpWork.BYE
    assert device.work_status == C.PnpWorkStatus.WAITING


async def test_start_flow_by_user_blocks_when_working(device, db_session, admin_user):
    """ChangeError wenn work_status == WORKING."""
    await crud_flow.set_device_flow(db_session, device, FM.FlowName.RELOAD)
    device.flow_run.start_next()
    await db_session.commit()
    assert device.work_status == C.PnpWorkStatus.WORKING

    with pytest.raises(ChangeError):
        await crud.start_flow_by_user(
            db_session, device, admin_user, FM.FlowName.DEFAULT_CONFIG
        )


async def test_start_flow_by_user_success(device, db_session, admin_user):
    """start_flow_by_user startet den Flow, Status → WAITING."""
    assert device.work_status == C.PnpWorkStatus.WAITING  # pre-condition

    result = await crud.start_flow_by_user(
        db_session, device, admin_user, FM.FlowName.RELOAD
    )
    assert device.flow_run.name == "RELOAD"
    assert device.work == C.PnpWork.RELOAD
    assert device.work_status == C.PnpWorkStatus.WAITING
    assert result is not None  # returns P.DetailReturn


async def test_start_flow_by_user_multi_step_flow(device, db_session, admin_user):
    """NETBOX_CONFIG ist ein Flow: der erste Schritt (DEVICE_AUTH) wird angefordert."""
    await crud.start_flow_by_user(
        db_session, device, admin_user, FM.FlowName.NETBOX_CONFIG
    )
    assert device.flow_run.name == "NETBOX_CONFIG"
    assert [e.work for e in device.flow_run.entries] == [
        C.PnpWork.DEVICE_AUTH,
        C.PnpWork.NETBOX_CONFIG,
    ]
    assert device.work == C.PnpWork.DEVICE_AUTH
    assert device.work_status == C.PnpWorkStatus.WAITING


async def test_assign_site_and_query(device, db_session, site):
    """update_device_site_by_siteSlug2 + get_devices_for_siteSlug."""
    await crud.update_device_site_by_siteSlug2(db_session, device, "dahn")
    assert device.site is not None
    assert device.site.slug == "dahn"

    devices_in_site = await crud.get_devices_for_siteSlug(db_session, "dahn")
    udis = [d.udi for d in devices_in_site]
    assert FIXTURE_UDI in udis


async def test_delete_device_removes_logs(device, db_session):
    """Logs anlegen, Device löschen → Device + Logs weg."""
    device_id = device.id
    await devlog.add_log_device_id(db_session, device_id, "log before delete", "tester")
    await devlog.add_log_device_id(db_session, device_id, "another log", "tester")

    await crud.delete_device(db_session, device)

    assert await crud.exists_device(db_session, "REMOVED_SECRET_17") is None

    log_q = select(D.DeviceLog).where(D.DeviceLog.device_id == device_id)
    remaining_logs = (await db_session.execute(log_q)).scalars().all()
    assert len(remaining_logs) == 0


async def test_logging_and_get_last_logs(device, db_session):
    """add_log_device_id × 3, get_last_logs gibt sie zurück (Limit)."""
    await devlog.add_log_device_id(db_session, device.id, "log one", "user1")
    await devlog.add_log_device_id(db_session, device.id, "log two", "user2")
    await devlog.add_log_device_id(db_session, device.id, "log three", "user3")

    logs = await devlog.get_last_logs(db_session, device.id, limit=2)
    assert len(logs) == 2

    all_logs = await devlog.get_last_logs(db_session, device.id, limit=10)
    assert len(all_logs) == 3


async def test_lookup_by_serial_ignores_udi(db_session):
    """The VID changes after an image install (V06 -> F0): the serial finds the device."""
    device = D.Device(
        udi="PID:VID-MODEL,VID:V06,SN:VIDSERIAL1",
        serial_number="VIDSERIAL1",
        model_type="VID-MODEL",
        ip_address="10.4.4.1",
    )
    db_session.add(device)
    await db_session.commit()
    try:
        found = await crud.exists_device(db_session, "VIDSERIAL1")
        assert found is not None and found.id == device.id
        # the UDI is informational and stays as it was first seen
        assert found.udi == "PID:VID-MODEL,VID:V06,SN:VIDSERIAL1"
    finally:
        await db_session.delete(device)
        await db_session.commit()


async def test_lookup_finds_stack_member(db_session):
    """A request with the serial of another stack member finds the stack device."""
    device = D.Device(
        udi="PID:STACK-MODEL,VID:F0,SN:STACKSERIAL1",
        serial_number="STACKSERIAL1",
        model_type="STACK-MODEL",
        ip_address="10.4.4.2",
        deviceinfo={
            "stack_info": {
                "stack": [
                    {"slot": 1, "serial": "STACKSERIAL1"},
                    {"slot": 2, "serial": "STACKSERIAL2"},
                ]
            }
        },
    )
    db_session.add(device)
    await db_session.commit()
    try:
        found = await crud.exists_device(db_session, "STACKSERIAL2")
        assert found is not None and found.id == device.id
        assert found.serial_number == "STACKSERIAL2"
    finally:
        await db_session.delete(device)
        await db_session.commit()


async def test_lookup_longer_serial_is_no_match(db_session):
    """A longer serial or a wildcard must not match a stack member serial."""
    device = D.Device(
        udi="PID:STACK-MODEL,VID:F0,SN:STACKSERIAL1",
        serial_number="STACKSERIAL1",
        model_type="STACK-MODEL",
        ip_address="10.4.4.3",
        deviceinfo={"stack_info": {"stack": [{"slot": 2, "serial": "STACKMEMBER2"}]}},
    )
    db_session.add(device)
    await db_session.commit()
    try:
        for sn in ("STACKMEMBER20", "STACKMEMBE", "STACK_EMBER2"):
            assert await crud.exists_device(db_session, sn) is None
    finally:
        await db_session.delete(device)
        await db_session.commit()


async def test_create_device_if_needed_uses_serial(db_session):
    """Same serial with a different UDI (VID) does not create a second device."""
    first = await crud.create_device_if_needed(
        db_session,
        D.Device(
            udi="PID:SER-MODEL,VID:V06,SN:SERSERIAL1",
            serial_number="SERSERIAL1",
            model_type="SER-MODEL",
            ip_address="10.5.5.1",
        ),
    )
    try:
        second = await crud.create_device_if_needed(
            db_session,
            D.Device(
                udi="PID:SER-MODEL,VID:F0,SN:SERSERIAL1",
                serial_number="SERSERIAL1",
                model_type="SER-MODEL",
                ip_address="10.5.5.1",
            ),
        )
        assert second.id == first.id
    finally:
        await db_session.delete(first)
        await db_session.commit()
