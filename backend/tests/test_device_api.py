import logging
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from opnp4nb import constants as C
from opnp4nb.crud import device as dev
from opnp4nb.crud import user as U
from opnp4nb.main import app
from opnp4nb.models import database_models as D
from opnp4nb.models import pydantic_models as P

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────
# Module-local fixtures
# ──────────────────────────────────────────────


@pytest.fixture(scope="module")
def client_limited(create_client: TestClient) -> TestClient:
    """Separate client, authenticated as Harald (NetboxConfig, sites: dahn/gulli/bonn)."""
    cl = TestClient(app)
    response = cl.put(
        "/login/",
        json={"preferred_username": "Harald.User@Hirsch.it", "password_clear": "test"},
    )
    assert response.status_code == 200, f"Harald login failed: {response.text}"
    token: str = response.json()["token"]
    cl.headers.update({"Authorization": f"Bearer {token}"})
    return cl


@pytest.fixture(scope="module")
def client_noperm(create_client: TestClient, db_session: Session) -> TestClient:
    """Client for a user with NetboxConfig role but no sites (triggers 403 on site access)."""
    new_user = P.NewUser(
        name="NoSite User",
        preferred_username="nosite@test.de",
        password_clear="test",
        role=C.UserRoles.NetboxConfig,
    )
    try:
        U.create_local_user(db_session, new_user)
    except Exception:
        pass  # user already exists from a previous run

    cl = TestClient(app)
    response = cl.put(
        "/login/",
        json={"preferred_username": "nosite@test.de", "password_clear": "test"},
    )
    assert response.status_code == 200, f"noperm login failed: {response.text}"
    token: str = response.json()["token"]
    cl.headers.update({"Authorization": f"Bearer {token}"})
    return cl


@pytest.fixture(scope="module")
def client_no_auth(create_client: TestClient) -> TestClient:
    """Unauthenticated TestClient – no Authorization header."""
    return TestClient(app)


@pytest.fixture
def temp_device(db_session: Session) -> Generator[D.Device, None, None]:
    """Creates a device for delete tests; cleans up afterwards."""
    d = D.Device(
        udi="PID:TEST-DELETE,VID:V01,SN:REMOVED_SECRET_8",
        serial_number="REMOVED_SECRET_8",
        model_type="TEST-DELETE",
        hostname="Switch_DELETE",
        work=C.PnpWork.BACKOFF,
        work_status=C.PnpWorkStatus.WAITING,
    )
    d = dev.create_device_if_needed(db_session, d)
    dev.update_device_site_by_siteSlug2(db_session, d, "bonn")
    yield d
    # Re-fetch to avoid detached-instance errors after HTTP delete
    existing = db_session.scalars(
        select(D.Device).where(D.Device.id == d.id)
    ).one_or_none()
    if existing:
        try:
            dev.delete_device(db_session, existing)
        except Exception:
            pass


# ──────────────────────────────────────────────
# 1. GET /device/ – all devices (Admin only)
# ──────────────────────────────────────────────


def test_get_all_devices_as_admin(client: TestClient) -> None:
    response = client.get("/device/")
    assert response.status_code == 200
    data: list[dict[str, object]] = response.json()
    assert isinstance(data, list)
    assert len(data) >= 3


def test_get_all_devices_no_auth(client_no_auth: TestClient) -> None:
    response = client_no_auth.get("/device/")
    assert response.status_code == 422


def test_get_all_devices_limited_user(client_limited: TestClient) -> None:
    response = client_limited.get("/device/")
    assert response.status_code == 403


# ──────────────────────────────────────────────
# 2. GET /device/{site_slug} – devices by site
# ──────────────────────────────────────────────


def test_get_devices_for_bonn_admin(client: TestClient) -> None:
    response = client.get("/device/bonn")
    assert response.status_code == 200
    data: list[dict[str, object]] = response.json()
    assert isinstance(data, list)
    assert len(data) == 3


def test_get_devices_for_bonn_limited(client_limited: TestClient) -> None:
    """Harald has bonn assigned, so access is allowed."""
    response = client_limited.get("/device/bonn")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_devices_unknown_site(client: TestClient) -> None:
    """Unknown site slug → NotFoundError (404)."""
    response = client.get("/device/nonexistentsite")
    assert response.status_code == 404


def test_get_devices_site_no_access(client_noperm: TestClient) -> None:
    """User with no sites assigned → PermissionDeniedError (403)."""
    response = client_noperm.get("/device/bonn")
    assert response.status_code == 403


def test_get_devices_no_auth(client_no_auth: TestClient) -> None:
    response = client_no_auth.get("/device/bonn")
    assert response.status_code == 422


# ──────────────────────────────────────────────
# 3. GET /device/id/{id} – device by ID
# ──────────────────────────────────────────────


def test_get_device_by_id_admin(client: TestClient) -> None:
    response = client.get("/device/id/1")
    assert response.status_code == 200
    data: dict[str, object] = response.json()
    assert data["id"] == 1


def test_get_device_not_found(client: TestClient) -> None:
    response = client.get("/device/id/99999")
    assert response.status_code == 404


def test_get_device_no_auth(client_no_auth: TestClient) -> None:
    response = client_no_auth.get("/device/id/1")
    assert response.status_code == 422


# ──────────────────────────────────────────────
# 4. GET /device/id/{id}/logs – last 20 logs
# ──────────────────────────────────────────────


def test_get_device_logs(client: TestClient) -> None:
    response = client.get("/device/id/1/logs")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_device_logs_not_found(client: TestClient) -> None:
    response = client.get("/device/id/99999/logs")
    assert response.status_code == 404


# ──────────────────────────────────────────────
# 5. PUT /device/id/{id}/work/{work} – assign work
# ──────────────────────────────────────────────


def test_set_work_reload(client: TestClient) -> None:
    response = client.put("/device/id/1/work/RELOAD")
    assert response.status_code == 200
    data: dict[str, object] = response.json()
    assert data["detail"]["result"] is not None


def test_set_work_invalid_work(client: TestClient) -> None:
    """Invalid work enum value → 422 (FastAPI path param validation)."""
    response = client.put("/device/id/1/work/INVALID_WORK")
    assert response.status_code == 422


def test_set_work_not_found(client: TestClient) -> None:
    response = client.put("/device/id/99999/work/RELOAD")
    assert response.status_code == 404


def test_set_work_no_auth(client_no_auth: TestClient) -> None:
    response = client_no_auth.put("/device/id/1/work/RELOAD")
    assert response.status_code == 422


# ──────────────────────────────────────────────
# 6. DELETE /device/id/{id} – delete device
# ──────────────────────────────────────────────


def test_delete_device_admin(client: TestClient, temp_device: D.Device) -> None:
    device_id = temp_device.id
    response = client.delete(f"/device/id/{device_id}")
    assert response.status_code == 200
    data: dict[str, object] = response.json()
    assert data is not None


def test_delete_device_not_found(client: TestClient) -> None:
    response = client.delete("/device/id/99999")
    assert response.status_code == 404


def test_delete_device_no_auth(client_no_auth: TestClient) -> None:
    response = client_no_auth.delete("/device/id/1")
    assert response.status_code == 422


# ──────────────────────────────────────────────
# 7. PUT /device/fixlost – fix lost devices
# ──────────────────────────────────────────────


def test_fixlost_admin(client: TestClient) -> None:
    response = client.put("/device/fixlost")
    assert response.status_code == 200


def test_fixlost_limited_user(client_limited: TestClient) -> None:
    response = client_limited.put("/device/fixlost")
    assert response.status_code == 403


def test_fixlost_no_auth(client_no_auth: TestClient) -> None:
    response = client_no_auth.put("/device/fixlost")
    assert response.status_code == 422
