import logging
from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from opnp4nb import constants as C
from opnp4nb.crud import config_file as CF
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
async def client_reloader(
    create_client: AsyncClient, db_session: AsyncSession
) -> AsyncGenerator[AsyncClient, None]:
    """Client with the lowest role - may read configs but not write them."""
    new_user = P.NewUser(
        name="Reloader User",
        preferred_username="reloader@test.de",
        password_clear="test",
        role=C.UserRoles.Reloader,
    )
    try:
        await U.create_local_user(db_session, new_user)
    except Exception:
        pass  # user already exists from a previous run

    async with _new_async_client() as cl:
        response = await cl.put(
            f"{API}/login",
            json={"preferred_username": "reloader@test.de", "password_clear": "test"},
        )
        assert response.status_code == 200, f"reloader login failed: {response.text}"
        token: str = response.json()["token"]
        cl.headers.update({"Authorization": f"Bearer {token}"})
        yield cl


@pytest.fixture(scope="module")
async def client_no_auth(
    create_client: AsyncClient,
) -> AsyncGenerator[AsyncClient, None]:
    """Unauthenticated client - no Authorization header."""
    async with _new_async_client() as cl:
        yield cl


@pytest.fixture
async def temp_config(db_session: AsyncSession) -> AsyncGenerator[D.ConfigFile, None]:
    """Creates a config file; cleans up afterwards."""
    new_config = P.NewConfigFile(
        name="pytest-temp-config",
        description="created by pytest",
        content="!\nhostname PYTEST-SW\n!\n",
    )
    config = await CF.create_config(db_session, new_config)
    yield config

    # Re-fetch to avoid detached-instance errors after an HTTP delete
    existing = (
        (
            await db_session.execute(
                select(D.ConfigFile).where(D.ConfigFile.id == config.id)
            )
        )
        .scalars()
        .one_or_none()
    )
    if existing:
        try:
            await CF.delete_config(db_session, existing)
        except Exception:
            pass


# ──────────────────────────────────────────────
# 1. GET /config - list
# ──────────────────────────────────────────────


async def test_get_all_configs_as_admin(
    client: AsyncClient, temp_config: D.ConfigFile
) -> None:
    response = await client.get(f"{API}/config")
    assert response.status_code == 200
    data: list[dict[str, object]] = response.json()
    assert isinstance(data, list)
    assert any(entry["name"] == temp_config.name for entry in data)


async def test_get_all_configs_as_reloader(client_reloader: AsyncClient) -> None:
    """The lowest role may read."""
    response = await client_reloader.get(f"{API}/config")
    assert response.status_code == 200


async def test_get_all_configs_no_auth(client_no_auth: AsyncClient) -> None:
    response = await client_no_auth.get(f"{API}/config")
    assert response.status_code in (401, 403)


# ──────────────────────────────────────────────
# 2. GET /config/{id}
# ──────────────────────────────────────────────


async def test_get_config_by_id(
    client: AsyncClient, temp_config: D.ConfigFile
) -> None:
    response = await client.get(f"{API}/config/{temp_config.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == temp_config.name
    assert data["content"] == "!\nhostname PYTEST-SW\n!\n"


async def test_get_config_unknown_id(client: AsyncClient) -> None:
    response = await client.get(f"{API}/config/999999")
    assert response.status_code == 404


# ──────────────────────────────────────────────
# 3. POST /config
# ──────────────────────────────────────────────


async def test_create_config(client: AsyncClient, db_session: AsyncSession) -> None:
    payload = {
        "name": "pytest-create",
        "description": "created over http",
        "content": "!\nhostname CREATED\n",
    }
    response = await client.post(f"{API}/config", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["id"] > 0
    assert data["name"] == "pytest-create"
    assert data["content"] == "!\nhostname CREATED\n"

    # cleanup
    delete_response = await client.delete(f"{API}/config/{data['id']}")
    assert delete_response.status_code == 200


async def test_create_config_duplicate_name(
    client: AsyncClient, temp_config: D.ConfigFile
) -> None:
    payload = {"name": temp_config.name, "content": ""}
    response = await client.post(f"{API}/config", json=payload)
    assert response.status_code == 409


async def test_create_config_too_large(client: AsyncClient) -> None:
    payload = {
        "name": "pytest-too-large",
        "content": "x" * (CF.MAX_CONFIG_CHARS + 1),
    }
    response = await client.post(f"{API}/config", json=payload)
    assert response.status_code == 400


async def test_create_config_as_reloader_forbidden(
    client_reloader: AsyncClient,
) -> None:
    payload = {"name": "pytest-forbidden", "content": ""}
    response = await client_reloader.post(f"{API}/config", json=payload)
    assert response.status_code == 403


# ──────────────────────────────────────────────
# 4. PUT /config/{id}
# ──────────────────────────────────────────────


async def test_update_config(client: AsyncClient, temp_config: D.ConfigFile) -> None:
    payload = {
        "name": "pytest-temp-config-renamed",
        "description": "changed",
        "content": "!\nhostname CHANGED\n",
    }
    response = await client.put(f"{API}/config/{temp_config.id}", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["name"] == "pytest-temp-config-renamed"
    assert data["content"] == "!\nhostname CHANGED\n"
    assert data["updated"] >= data["created"]


async def test_update_config_normalizes_crlf(
    client: AsyncClient, temp_config: D.ConfigFile
) -> None:
    """
    The most important test here: CRLF in -> LF out. Without it the editor
    stays 'dirty' forever after saving a config pasted from windows.
    """
    payload = {
        "name": temp_config.name,
        "description": temp_config.description,
        "content": "!\r\nhostname CRLF\r\n!\r\n",
    }
    response = await client.put(f"{API}/config/{temp_config.id}", json=payload)
    assert response.status_code == 200
    assert response.json()["content"] == "!\nhostname CRLF\n!\n"

    # and it stays stable on a second round trip
    reread = await client.get(f"{API}/config/{temp_config.id}")
    assert reread.json()["content"] == "!\nhostname CRLF\n!\n"


def test_insert_default_interfaces() -> None:
    content = (
        "!\n"
        "hostname SWITCH\n"
        "interface GigabitEthernet0/1\n"
        " description uplink\n"
        " switchport mode trunk\n"
        "no interface GigabitEthernet0/2\n"
        "interface Vlan1\n"
        " ip address 10.0.0.1 255.255.255.0\n"
        "!\n"
    )

    result = CF.insert_default_interfaces(content)

    assert result == (
        "!\n"
        "hostname SWITCH\n"
        "default interface GigabitEthernet0/1\n"
        "interface GigabitEthernet0/1\n"
        " description uplink\n"
        " switchport mode trunk\n"
        "no interface GigabitEthernet0/2\n"
        "default interface Vlan1\n"
        "interface Vlan1\n"
        " ip address 10.0.0.1 255.255.255.0\n"
        "!\n"
    )


async def test_update_config_keeps_own_name(
    client: AsyncClient, temp_config: D.ConfigFile
) -> None:
    """Saving without renaming must not trip the uniqueness check."""
    payload = {
        "name": temp_config.name,
        "description": temp_config.description,
        "content": "!\nhostname SAME NAME\n",
    }
    response = await client.put(f"{API}/config/{temp_config.id}", json=payload)
    assert response.status_code == 200


async def test_update_config_duplicate_name(
    client: AsyncClient, temp_config: D.ConfigFile
) -> None:
    other = await client.post(
        f"{API}/config", json={"name": "pytest-other", "content": ""}
    )
    assert other.status_code == 200
    other_id = other.json()["id"]

    try:
        response = await client.put(
            f"{API}/config/{temp_config.id}",
            json={"name": "pytest-other", "content": ""},
        )
        assert response.status_code == 409
    finally:
        await client.delete(f"{API}/config/{other_id}")


async def test_update_config_unknown_id(client: AsyncClient) -> None:
    response = await client.put(
        f"{API}/config/999999", json={"name": "nope", "content": ""}
    )
    assert response.status_code == 404


# ──────────────────────────────────────────────
# 5. DELETE /config/{id}
# ──────────────────────────────────────────────


async def test_delete_config(client: AsyncClient) -> None:
    created = await client.post(
        f"{API}/config", json={"name": "pytest-delete-me", "content": "!\n"}
    )
    assert created.status_code == 200
    config_id = created.json()["id"]

    response = await client.delete(f"{API}/config/{config_id}")
    assert response.status_code == 200
    assert "detail" in response.json()
    assert "pytest-delete-me" in response.json()["detail"]["message"]

    # second delete -> 404
    again = await client.delete(f"{API}/config/{config_id}")
    assert again.status_code == 404


async def test_delete_config_as_reloader_forbidden(
    client_reloader: AsyncClient, temp_config: D.ConfigFile
) -> None:
    response = await client_reloader.delete(f"{API}/config/{temp_config.id}")
    assert response.status_code == 403
