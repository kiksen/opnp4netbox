from types import SimpleNamespace

import pytest
from httpx import AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from opnp4nb import dependencies
from opnp4nb.crud import model_type as MT
from opnp4nb.exceptions import NotFoundError, UnreachbleError, WrongValueError
from opnp4nb.helper.version import compare_versions
from opnp4nb.main import app
from opnp4nb.models import database_models as D

pytestmark = pytest.mark.asyncio(loop_scope="session")


class FakeNb:
    def __init__(self, result=None, error=None):
        self.result = result or []
        self.error = error

    async def get_device_types_by_names(self, names, cf_file, cf_version):
        if self.error:
            raise self.error
        return [r for r in self.result if r.device_type in names]


def _dt(name, filename="", version="", error=""):
    return SimpleNamespace(
        device_type=name,
        firmware_filename=filename,
        firmware_version=version,
        platform="IOS-XE" if filename else "",
        flash="bootflash:" if filename else "",
        error=error,
    )


@pytest.fixture(autouse=True)
async def clean_table(db_session: AsyncSession):
    await db_session.execute(delete(D.ModelType))
    await db_session.commit()
    yield
    await db_session.execute(delete(D.ModelType))
    await db_session.commit()


@pytest.mark.parametrize(
    "current,target,expected",
    [
        ("17.9.4a", "17.9.4a", "ok"),
        ("17.09.04a", "17.9.4a", "ok"),
        (" 17.9.4A ", "17.9.4a", "ok"),
        ("17.6.1", "17.9.4a", "outdated"),
        (None, "17.9.4a", "unknown"),
        ("17.9.4a", None, "unknown"),
        ("", "", "unknown"),
    ],
)
def test_compare_versions(current, target, expected):
    assert compare_versions(current, target) == expected


async def test_sync_creates_and_updates(db_session: AsyncSession):
    nb = FakeNb([_dt("TEST-A", "a.bin", "17.9.4a")])
    db_session.add(D.ModelType(name="TEST-A"))
    await db_session.commit()

    rows = await MT.sync_model_types(db_session, nb)
    row = next(r for r in rows if r.name == "TEST-A")
    assert (row.firmware_filename, row.firmware_version) == ("a.bin", "17.9.4a")
    assert row.in_netbox is True and row.error == "" and row.synced_at is not None

    fw = await MT.get_firmware_for_model(db_session, "TEST-A")
    assert fw.flash == "bootflash:"


async def test_sync_error_keeps_last_values(db_session: AsyncSession):
    db_session.add(D.ModelType(name="TEST-A"))
    await db_session.commit()
    await MT.sync_model_types(db_session, FakeNb([_dt("TEST-A", "a.bin", "1.0")]))
    rows = await MT.sync_model_types(
        db_session, FakeNb([_dt("TEST-A", error="not found")])
    )
    row = next(r for r in rows if r.name == "TEST-A")
    assert row.in_netbox is False and row.error == "not found"
    assert row.firmware_filename == "a.bin" and row.firmware_version == "1.0"


async def test_sync_netbox_unreachable(db_session: AsyncSession):
    with pytest.raises(UnreachbleError):
        await MT.sync_model_types(db_session, FakeNb(error=UnreachbleError("down")))


async def test_get_firmware_errors(db_session: AsyncSession):
    with pytest.raises(NotFoundError):
        await MT.get_firmware_for_model(db_session, "NOPE")
    db_session.add(D.ModelType(name="TEST-B"))
    await db_session.commit()
    with pytest.raises(WrongValueError):
        await MT.get_firmware_for_model(db_session, "TEST-B")


async def test_api(client: AsyncClient, db_session: AsyncSession):
    app.dependency_overrides[dependencies.get_inventory_adapter] = lambda: FakeNb(
        [_dt("TEST-A", "a.bin", "17.9.4a")]
    )
    db_session.add(D.ModelType(name="TEST-A"))
    await db_session.commit()

    response = await client.put("/api/v1/devicetype/sync")
    assert response.status_code == 200, response.text
    assert any(d["device_type"] == "TEST-A" for d in response.json())

    response = await client.get("/api/v1/devicetype/TEST-A")
    assert response.status_code == 200
    assert response.json()["firmware_version"] == "17.9.4a"
    assert (await client.get("/api/v1/devicetype/NOPE")).status_code == 404
    app.dependency_overrides[dependencies.get_inventory_adapter] = lambda: object()


async def test_device_version_status(db_session: AsyncSession):
    device = D.Device(
        udi="PID:TEST-A,VID:V,SN:ZZ1",
        serial_number="ZZ1",
        model_type="TEST-A",
        deviceinfo={"software_version": "17.6.1"},
    )
    db_session.add_all([device, D.ModelType(name="TEST-A", firmware_version="17.9.4a")])
    await db_session.commit()
    try:
        await db_session.refresh(device)
        assert device.target_version == "17.9.4a"
        assert device.version_status == "outdated"
    finally:
        await db_session.delete(device)
        await db_session.commit()
