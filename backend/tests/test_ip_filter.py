import pytest
from httpx import ASGITransport, AsyncClient

from opnp4nb import dependencies
from opnp4nb.config import config
from opnp4nb.exceptions import UnreachbleError
from opnp4nb.main import app
from opnp4nb.pnp.ip_filter import IpFilter

pytestmark = pytest.mark.asyncio(loop_scope="session")


def _pfx(prefix, **extra):
    if isinstance(prefix, dict):
        return prefix
    return {"prefix": prefix, **extra}


class FakeNb:
    def __init__(self, by_role: dict[str, list[str]], error_role: str | None = None):
        self.by_role = {k: [_pfx(p) for p in v] for k, v in by_role.items()}
        self.error_role = error_role

    async def get_prefixes(self, api_filter):
        role = api_filter["role"]
        if role == self.error_role:
            raise UnreachbleError("down")
        return self.by_role.get(role, [])


async def test_entry_mapping():
    full = {
        "prefix": "10.0.0.0/24",
        "description": "mgmt",
        "role": {"slug": "network-management"},
        "vlan": {"vid": 10, "name": "MGMT"},
        "status": {"value": "active"},
        "tenant": {"slug": "lab"},
        "scope_type": "dcim.site",
        "scope": {"id": 2, "slug": "dahn", "name": "Dahn"},
    }
    region = {
        "prefix": "10.2.0.0/24",
        "scope_type": "dcim.region",
        "scope": {"id": 3, "slug": "eu"},
    }
    f = await _loaded({"a": [full, "10.1.0.0/24", region]}, [{"role": "a"}])
    m = f.to_model(True)
    assert m.loaded and m.loaded_at is not None
    assert m.include[0].model_dump() == {
        "prefix": "10.0.0.0/24",
        "description": "mgmt",
        "role": "network-management",
        "vlan_vid": 10,
        "vlan_name": "MGMT",
        "status": "active",
        "tenant": "lab",
        "site": "dahn",
        "source_filter": {"role": "a"},
    }
    bare = m.include[1]
    assert bare.description == ""
    assert bare.role is None and bare.vlan_vid is None and bare.tenant is None
    assert bare.site is None
    assert m.include[2].site is None  # scope is a region, not a site


async def _loaded(by_role, filters, error_role=None) -> IpFilter:
    f = IpFilter()
    await f.load(FakeNb(by_role, error_role), filters)
    return f


async def test_union_of_filters():
    f = await _loaded(
        {"a": ["10.0.0.0/24"], "b": ["192.168.1.0/24", "2001:db8::/32"]},
        [{"role": "a"}, {"role": "b"}],
    )
    assert f.allows("10.0.0.5")
    assert f.allows("192.168.1.9")
    assert f.allows("2001:db8::1")
    assert not f.allows("10.0.1.5")


async def test_exclude_wins_and_marker_is_not_sent():
    f = await _loaded(
        {"a": ["10.0.0.0/16"], "x": ["10.0.5.0/24"]},
        [{"role": "a"}, {"role": "x", "exclude": True}],
    )
    assert f.allows("10.0.1.1")
    assert not f.allows("10.0.5.1")


async def test_invalid_or_missing_ip_denied():
    f = await _loaded({"a": ["10.0.0.0/24"]}, [{"role": "a"}])
    assert not f.allows("not-an-ip")
    assert not f.allows("")
    assert not f.allows(None)


async def test_nothing_loaded_denies_all():
    assert not IpFilter().allows("10.0.0.1")
    f = await _loaded({}, [{"role": "a"}])
    assert not f.allows("10.0.0.1")


async def test_failing_filter_is_skipped():
    f = await _loaded(
        {"a": ["10.0.0.0/24"], "b": ["10.1.0.0/24"]},
        [{"role": "a"}, {"role": "b"}],
        error_role="b",
    )
    assert f.allows("10.0.0.1")
    assert not f.allows("10.1.0.1")


@pytest.fixture
def pnp_client_factory(monkeypatch):
    def make(ip: str, enable: bool, ip_filter: IpFilter | None):
        monkeypatch.setattr(config, "PNP_IP_FILTER_ENABLE", enable)
        monkeypatch.setattr(app.state, "ip_filter", ip_filter, raising=False)
        app.dependency_overrides[dependencies.get_inventory_adapter] = lambda: object()
        return AsyncClient(
            transport=ASGITransport(app=app, client=(ip, 12345)),
            base_url="http://test",
        )

    yield make
    app.dependency_overrides.pop(dependencies.get_inventory_adapter, None)


async def test_router_filter_off(pnp_client_factory):
    async with pnp_client_factory("203.0.113.9", False, None) as c:
        assert (await c.get("/pnp/HELLO")).status_code == 200


async def test_router_allowed_and_denied(pnp_client_factory):
    f = await _loaded({"a": ["10.0.0.0/24"]}, [{"role": "a"}])
    async with pnp_client_factory("10.0.0.7", True, f) as c:
        assert (await c.get("/pnp/HELLO")).status_code == 200
    async with pnp_client_factory("203.0.113.9", True, f) as c:
        assert (await c.get("/pnp/HELLO")).status_code == 403
        assert (await c.get("/pnp/")).status_code == 403
        assert (await c.post("/pnp/WORK-REQUEST", content="<x/>")).status_code == 403


async def test_router_fail_closed_without_filter(pnp_client_factory):
    async with pnp_client_factory("10.0.0.7", True, None) as c:
        assert (await c.get("/pnp/HELLO")).status_code == 403


async def test_endpoint(client, monkeypatch):
    f = await _loaded(
        {"a": ["10.0.0.0/24"], "x": ["10.0.5.0/24"]},
        [{"role": "a"}, {"role": "x", "exclude": True}],
    )
    monkeypatch.setattr(config, "PNP_IP_FILTER_ENABLE", True)
    monkeypatch.setattr(app.state, "ip_filter", f, raising=False)
    body = (await client.get("/api/v1/pnp-ip-filter")).json()
    assert body["filter_enabled"] is True and body["loaded"] is True
    assert [n["prefix"] for n in body["include"]] == ["10.0.0.0/24"]
    assert [n["prefix"] for n in body["exclude"]] == ["10.0.5.0/24"]
    assert body["filters"] == [{"role": "a"}, {"role": "x", "exclude": True}]


async def test_endpoint_enabled_but_not_loaded(client, monkeypatch):
    monkeypatch.setattr(config, "PNP_IP_FILTER_ENABLE", True)
    monkeypatch.setattr(app.state, "ip_filter", IpFilter(), raising=False)
    body = (await client.get("/api/v1/pnp-ip-filter")).json()
    assert body["filter_enabled"] is True and body["loaded"] is False
    assert body["include"] == [] and body["loaded_at"] is None


async def test_endpoint_filter_off(client, monkeypatch):
    monkeypatch.setattr(config, "PNP_IP_FILTER_ENABLE", False)
    body = (await client.get("/api/v1/pnp-ip-filter")).json()
    assert body["filter_enabled"] is False
