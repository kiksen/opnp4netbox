import logging
from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from opnp4nb import constants as C
from opnp4nb.crud import device as dev
from opnp4nb.crud import user as U
from opnp4nb.main import app
from opnp4nb.models import database_models as D
from opnp4nb.models import pydantic_models as P

logger = logging.getLogger(__name__)

pytestmark = pytest.mark.asyncio(loop_scope="session")

API = "/api/v1"


def _new_async_client() -> AsyncClient:
    """Fresh AsyncClient against the in-process app (overrides live on the app)."""
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


# ──────────────────────────────────────────────
# Module-local fixtures
# ──────────────────────────────────────────────


@pytest.fixture(scope="module")
async def client_limited(
    create_client: AsyncClient,
) -> AsyncGenerator[AsyncClient, None]:
    """Separate client, authenticated as Harald (NetboxConfig, sites: dahn/gulli/bonn)."""
    async with _new_async_client() as cl:
        response = await cl.put(
            f"{API}/login",
            json={
                "preferred_username": "Harald.User@Hirsch.it",
                "password_clear": "test",
            },
        )
        assert response.status_code == 200, f"Harald login failed: {response.text}"
        token: str = response.json()["token"]
        cl.headers.update({"Authorization": f"Bearer {token}"})
        yield cl


@pytest.fixture(scope="module")
async def client_noperm(
    create_client: AsyncClient, db_session: AsyncSession
) -> AsyncGenerator[AsyncClient, None]:
    """Client for a user with NetboxConfig role but no sites (triggers 403 on site access)."""
    new_user = P.NewUser(
        name="NoSite User",
        preferred_username="nosite@test.de",
        password_clear="test",
        role=C.UserRoles.NetboxConfig,
    )
    try:
        await U.create_local_user(db_session, new_user)
    except Exception:
        pass  # user already exists from a previous run

    async with _new_async_client() as cl:
        response = await cl.put(
            f"{API}/login",
            json={"preferred_username": "nosite@test.de", "password_clear": "test"},
        )
        assert response.status_code == 200, f"noperm login failed: {response.text}"
        token: str = response.json()["token"]
        cl.headers.update({"Authorization": f"Bearer {token}"})
        yield cl


@pytest.fixture(scope="module")
async def client_no_auth(
    create_client: AsyncClient,
) -> AsyncGenerator[AsyncClient, None]:
    """Unauthenticated client – no Authorization header."""
    async with _new_async_client() as cl:
        yield cl


@pytest.fixture
async def temp_device(db_session: AsyncSession) -> AsyncGenerator[D.Device, None]:
    """Creates a device for delete tests; cleans up afterwards."""
    d = D.Device(
        udi="PID:TEST-DELETE,VID:V01,SN:REMOVED_SECRET_8",
        serial_number="REMOVED_SECRET_8",
        model_type="TEST-DELETE",
        hostname="Switch_DELETE",
        work=C.PnpWork.BACKOFF,
        work_status=C.PnpWorkStatus.WAITING,
    )
    d = await dev.create_device_if_needed(db_session, d)
    await dev.update_device_site_by_siteSlug2(db_session, d, "bonn")
    yield d
    # Re-fetch to avoid detached-instance errors after HTTP delete
    existing = (
        (await db_session.execute(select(D.Device).where(D.Device.id == d.id)))
        .scalars()
        .one_or_none()
    )
    if existing:
        try:
            await dev.delete_device(db_session, existing)
        except Exception:
            pass


# ──────────────────────────────────────────────
# 1. GET /device – all devices (Admin only)
# ──────────────────────────────────────────────


async def test_get_all_devices_as_admin(client: AsyncClient) -> None:
    response = await client.get(f"{API}/device")
    assert response.status_code == 200
    data: list[dict[str, object]] = response.json()
    assert isinstance(data, list)
    assert len(data) >= 3


async def test_get_all_devices_no_auth(client_no_auth: AsyncClient) -> None:
    response = await client_no_auth.get(f"{API}/device")
    assert response.status_code == 401


async def test_get_all_devices_limited_user(client_limited: AsyncClient) -> None:
    response = await client_limited.get(f"{API}/device")
    assert response.status_code == 403


# ──────────────────────────────────────────────
# 2. GET /device/{id} – device by ID
# ──────────────────────────────────────────────


async def test_get_device_by_id_admin(client: AsyncClient) -> None:
    response = await client.get(f"{API}/device/1")
    assert response.status_code == 200
    data: dict[str, object] = response.json()
    assert data["id"] == 1


async def test_get_device_not_found(client: AsyncClient) -> None:
    response = await client.get(f"{API}/device/99999")
    assert response.status_code == 404


async def test_get_device_no_auth(client_no_auth: AsyncClient) -> None:
    response = await client_no_auth.get(f"{API}/device/1")
    assert response.status_code == 401


# ──────────────────────────────────────────────
# 3. GET /device/{id}/logs – last 20 logs
# ──────────────────────────────────────────────


async def test_get_device_logs(client: AsyncClient) -> None:
    response = await client.get(f"{API}/device/1/logs")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


async def test_get_device_logs_not_found(client: AsyncClient) -> None:
    response = await client.get(f"{API}/device/99999/logs")
    assert response.status_code == 404


# ──────────────────────────────────────────────
# 4. PATCH /device/{id}/work/{work} – assign work
# ──────────────────────────────────────────────


async def test_set_work_reload(client: AsyncClient) -> None:
    response = await client.patch(f"{API}/device/1/work/RELOAD")
    assert response.status_code == 200
    data: dict[str, object] = response.json()
    assert data["detail"]["result"] is not None


async def test_set_work_invalid_work(client: AsyncClient) -> None:
    """Invalid work enum value → 422 (FastAPI path param validation)."""
    response = await client.patch(f"{API}/device/1/work/INVALID_WORK")
    assert response.status_code == 422


async def test_set_work_not_found(client: AsyncClient) -> None:
    response = await client.patch(f"{API}/device/99999/work/RELOAD")
    assert response.status_code == 404


async def test_set_work_no_auth(client_no_auth: AsyncClient) -> None:
    response = await client_no_auth.patch(f"{API}/device/1/work/RELOAD")
    assert response.status_code == 401


# ──────────────────────────────────────────────
# 4b. /flows and /device/{id}/flow
# ──────────────────────────────────────────────


async def test_get_flows_lists_only_user_flows_sorted(client: AsyncClient) -> None:
    response = await client.get(f"{API}/flows")
    assert response.status_code == 200
    flows = response.json()
    names = [f["name"] for f in flows]

    assert "RELOAD" in names
    assert "DAY0" not in names  # system flow
    assert "BYE" not in names

    groups = [g.value for g in C.FlowGroup]
    positions = [groups.index(f["group"]) for f in flows]
    assert positions == sorted(positions)


async def test_get_flows_needs_netbox(client: AsyncClient) -> None:
    flows = {f["name"]: f for f in (await client.get(f"{API}/flows")).json()}

    assert flows["RELOAD"]["needs_netbox"] is False


async def test_get_flows_no_auth(client_no_auth: AsyncClient) -> None:
    response = await client_no_auth.get(f"{API}/flows")
    assert response.status_code == 401


async def test_set_flow_reload(client: AsyncClient) -> None:
    response = await client.patch(f"{API}/device/1/flow/RELOAD")
    assert response.status_code == 200
    assert response.json()["detail"]["result"] is not None


async def test_set_flow_system_flow_denied(client: AsyncClient) -> None:
    response = await client.patch(f"{API}/device/1/flow/DAY0")
    assert response.status_code == 403


async def test_set_flow_unknown_flow(client: AsyncClient) -> None:
    response = await client.patch(f"{API}/device/1/flow/NOPE")
    assert response.status_code == 422


async def test_set_flow_step_not_in_flow(client: AsyncClient) -> None:
    response = await client.patch(
        f"{API}/device/1/flow/RELOAD", json=[{"work": "TERMINATE"}]
    )
    assert response.status_code == 400


async def test_set_flow_bulk(client: AsyncClient) -> None:
    response = await client.patch(
        f"{API}/device/bulk/flow", json={"flow": "RELOAD", "ids": [1]}
    )
    assert response.status_code == 200
    assert len(response.json()) == 1


async def test_set_flow_bulk_system_flow_denied(client: AsyncClient) -> None:
    response = await client.patch(
        f"{API}/device/bulk/flow", json={"flow": "DAY0", "ids": [1]}
    )
    assert response.status_code == 403


async def test_delete_flow(client: AsyncClient) -> None:
    await client.patch(f"{API}/device/1/flow/RELOAD")
    response = await client.delete(f"{API}/device/1/flow")
    assert response.status_code == 200


# ──────────────────────────────────────────────
# 5. DELETE /device/{id} – delete device
# ──────────────────────────────────────────────


async def test_delete_device_admin(client: AsyncClient, temp_device: D.Device) -> None:
    device_id = temp_device.id
    response = await client.delete(f"{API}/device/{device_id}")
    assert response.status_code == 200
    data: dict[str, object] = response.json()
    assert data is not None


async def test_delete_device_not_found(client: AsyncClient) -> None:
    response = await client.delete(f"{API}/device/99999")
    assert response.status_code == 404


async def test_delete_device_no_auth(client_no_auth: AsyncClient) -> None:
    response = await client_no_auth.delete(f"{API}/device/1")
    assert response.status_code == 401


# ──────────────────────────────────────────────
# 6. POST /device/fixlost – fix lost devices
# ──────────────────────────────────────────────


async def test_fixlost_admin(client: AsyncClient) -> None:
    response = await client.post(f"{API}/device/fixlost")
    assert response.status_code == 200


async def test_fixlost_limited_user(client_limited: AsyncClient) -> None:
    response = await client_limited.post(f"{API}/device/fixlost")
    assert response.status_code == 403


async def test_fixlost_no_auth(client_no_auth: AsyncClient) -> None:
    response = await client_no_auth.post(f"{API}/device/fixlost")
    assert response.status_code == 401
