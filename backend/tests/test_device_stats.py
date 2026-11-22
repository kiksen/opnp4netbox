"""
Tests for the device counts: crud.device.get_device_stats and the endpoints
GET /api/v1/device/stats and GET /api/v1/site/{slug}/stats.
"""

from collections.abc import AsyncGenerator
from datetime import datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from opnp4nb.config import config
from opnp4nb.crud import base as B
from opnp4nb.crud import device as dev
from opnp4nb.main import app
from opnp4nb.models import database_models as D

pytestmark = pytest.mark.asyncio(loop_scope="session")

API = "/api/v1"


def _device(serial: str, seen_ago: timedelta, idle_ago: timedelta) -> D.Device:
    now = datetime.now(timezone.utc)
    return D.Device(
        udi=f"PID:STATS,VID:V01,SN:{serial}",
        serial_number=serial,
        model_type="STATS",
        hostname=f"stats-{serial}",
        last_seen=now - seen_ago,
        first_seen=now - timedelta(days=30),
        idle_since=now - idle_ago,
    )


@pytest.fixture
async def stats_devices(db_session: AsyncSession) -> AsyncGenerator[D.Site, None]:
    """Four devices in the site dahn, removed after the test."""
    site = await B.get_site(db_session, "dahn")
    minute, day = timedelta(minutes=1), timedelta(days=1)
    devices = [
        _device("STATS1", 1 * minute, day),  # seen within 5 minutes, slow phase
        _device("STATS2", 4 * minute, 1 * minute),  # seen within 5 minutes, fast phase
        _device("STATS3", 10 * minute, day),  # seen within 15 minutes
        _device("STATS4", 20 * minute, day),  # older
    ]
    for device in devices:
        device.site_id = site.id
        db_session.add(device)
    await db_session.commit()

    yield site

    await db_session.execute(delete(D.Device).where(D.Device.model_type == "STATS"))
    await db_session.commit()


async def test_stats_count_by_last_seen(
    db_session: AsyncSession, stats_devices: D.Site, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config, "BACKOFF_ENABLE", True)
    monkeypatch.setattr(config, "BACKOFF_FAST_HOURS", 3.0)

    five = await dev.get_device_stats(db_session, 5, stats_devices)
    fifteen = await dev.get_device_stats(db_session, 15, stats_devices)

    # the site may hold other test devices, the four counted ones are included:
    # seen 1, 4, 10 and 20 minutes ago, only STATS2 is in the fast phase
    assert five.total >= 4
    assert fifteen.online - five.online >= 1  # STATS3, 10 minutes ago
    assert five.online >= 2  # STATS1 and STATS2
    assert five.online <= five.total
    assert five.fast_phase >= 1


async def test_stats_fast_phase_is_total_without_backoff(
    db_session: AsyncSession, stats_devices: D.Site, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config, "BACKOFF_ENABLE", False)

    stats = await dev.get_device_stats(db_session, 5, stats_devices)

    assert stats.fast_phase == stats.total


async def test_stats_of_site_without_test_devices(db_session: AsyncSession) -> None:
    site = await B.get_site(db_session, "munich")
    stats = await dev.get_device_stats(db_session, 5, site)
    assert stats.online <= stats.total


async def test_endpoints_as_admin(client: AsyncClient, stats_devices: D.Site) -> None:
    keys = {"total", "online", "fast_phase", "generated_at"}

    all_sites = await client.get(f"{API}/device/stats")
    one_site = await client.get(f"{API}/site/{stats_devices.slug}/stats?minutes=60")

    assert all_sites.status_code == 200
    assert one_site.status_code == 200
    assert set(all_sites.json()) == keys
    assert set(one_site.json()) == keys
    assert all_sites.json()["total"] >= one_site.json()["total"] >= 4
    assert one_site.json()["online"] >= 4  # all four test devices within 60 minutes

    generated_at = datetime.fromisoformat(all_sites.json()["generated_at"])
    assert generated_at.tzinfo is not None
    assert abs(datetime.now(timezone.utc) - generated_at) < timedelta(seconds=10)


async def test_minutes_is_limited(client: AsyncClient) -> None:
    assert (await client.get(f"{API}/device/stats?minutes=0")).status_code == 422
    assert (await client.get(f"{API}/device/stats?minutes=100000")).status_code == 422


async def test_endpoints_permissions(create_client: AsyncClient) -> None:
    """Harald has the sites dahn/gulli/bonn and is no admin."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as cl:
        login = await cl.put(
            f"{API}/login",
            json={
                "preferred_username": "Harald.User@Hirsch.it",
                "password_clear": "test",
            },
        )
        cl.headers.update({"Authorization": f"Bearer {login.json()['token']}"})

        assert (await cl.get(f"{API}/site/dahn/stats")).status_code == 200
        assert (await cl.get(f"{API}/site/not-assigned/stats")).status_code == 403
        assert (await cl.get(f"{API}/device/stats")).status_code == 403
