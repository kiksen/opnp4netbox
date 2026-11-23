import pytest
from netboxcustom.exceptions import NetboxCustomHttpError

from opnp4nb import dependencies
from opnp4nb.config import config
from opnp4nb.exceptions import UnreachbleError, WrongValueError
from opnp4nb.main import app
from opnp4nb.netbox.netbox_adapter import NetBoxAdapter

pytestmark = pytest.mark.asyncio(loop_scope="session")

PREFIXES = [
    {"prefix": "10.0.0.0/24", "scope_type": "dcim.site", "scope": {"slug": "dahn"}},
    {"prefix": "10.0.1.0/24", "scope_type": "dcim.region", "scope": {"slug": "south"}},
    {"prefix": "10.0.2.0/24", "scope_type": None, "scope": None},
]


class FakeNb:
    async def get_prefixes(self, api_filter):
        return PREFIXES


class DownNb:
    async def get_prefixes(self, api_filter):
        raise UnreachbleError("netbox down")


@pytest.fixture
def use_nb():
    def use(nb):
        app.dependency_overrides[dependencies.get_inventory_adapter] = lambda: nb

    yield use
    # conftest installs a stub for routes without a netbox, restore it
    app.dependency_overrides[dependencies.get_inventory_adapter] = lambda: object()


async def test_site_assignment(client, monkeypatch, use_nb):
    monkeypatch.setattr(config.NETBOX, "SITE_PREFIX_FILTER", {"role": "a"})
    use_nb(FakeNb())
    body = (await client.get("/api/v1/site-assignment")).json()
    assert body["filter"] == {"role": "a"}
    assert body["total"] == 3
    assert [(n["prefix"], n["site"]) for n in body["networks"]] == [
        ("10.0.0.0/24", "dahn"),
        ("10.0.1.0/24", None),
        ("10.0.2.0/24", None),
    ]
    assert body["errors"] == []
    assert body["loaded_at"]


async def test_site_assignment_empty_filter_returns_only_total(
    client, monkeypatch, use_nb
):
    monkeypatch.setattr(config.NETBOX, "SITE_PREFIX_FILTER", {})
    use_nb(FakeNb())
    body = (await client.get("/api/v1/site-assignment")).json()
    assert body["filter"] == {}
    assert body["total"] == 3
    assert body["networks"] == []


async def test_site_assignment_netbox_error(client, monkeypatch, use_nb):
    monkeypatch.setattr(config.NETBOX, "SITE_PREFIX_FILTER", {"role": "a"})
    use_nb(DownNb())
    body = (await client.get("/api/v1/site-assignment")).json()
    assert body["networks"] == [] and body["total"] == 0
    assert body["errors"] == [{"filter": {"role": "a"}, "message": "netbox down"}]


@pytest.mark.parametrize(
    "status, exc",
    [(400, WrongValueError), (401, UnreachbleError), (500, UnreachbleError)],
)
async def test_adapter_get_prefixes_maps_http_errors(status, exc):
    class Nb:
        async def _fetch_all(self, path, params):
            raise NetboxCustomHttpError(status, "http://nb/api/ipam/prefixes/", "body")

    with pytest.raises(exc, match="body"):
        await NetBoxAdapter(Nb()).get_prefixes({"role": "x"})
