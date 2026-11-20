import pytest
from httpx import AsyncClient

from opnp4nb.config import config
from opnp4nb.helper import entra_graph

pytestmark = pytest.mark.asyncio(loop_scope="session")

API = "/api/v1"

GROUP_A = "11111111-1111-1111-1111-111111111111"
GROUP_B = "22222222-2222-2222-2222-222222222222"
ANNA = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
BOB = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"


def _member(oid: str, name: str) -> dict:
    return {
        "id": oid,
        "displayName": name,
        "userPrincipalName": f"{name.lower()}@test.de",
        "mail": None,
    }


@pytest.fixture
def fake_graph(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Replaces the Graph call. Group A has two pages (Anna, Bob), group B has only Anna.
    """
    graph = config.ENTRA.GRAPH_URL
    responses = {
        f"{graph}/groups": None,  # answered by the filter below
        f"{graph}/groups/{GROUP_A}/transitiveMembers/microsoft.graph.user": {
            "value": [_member(ANNA, "Anna")],
            "@odata.nextLink": "https://graph.test/page2",
        },
        "https://graph.test/page2": {"value": [_member(BOB, "Bob")]},
        f"{graph}/groups/{GROUP_B}/transitiveMembers/microsoft.graph.user": {
            "value": [_member(ANNA, "Anna")]
        },
    }
    groups = {"group-a": GROUP_A, "group-b": GROUP_B}

    async def fake_graph_get(client, url, params=None) -> dict:
        if url == f"{graph}/groups":
            name = params["$filter"].split("'")[1]
            if name not in groups:
                return {"value": []}
            return {"value": [{"id": groups[name], "displayName": name}]}
        return responses[url]

    monkeypatch.setattr(entra_graph, "graph_get", fake_graph_get)
    monkeypatch.setattr(config.ENTRA, "GROUPS", ["group-a", "group-b"])


async def test_entra_groups(client: AsyncClient, fake_graph: None) -> None:
    response = await client.get(f"{API}/user/entra/groups")

    assert response.status_code == 200
    assert [g["name"] for g in response.json()] == ["group-a", "group-b"]


async def test_entra_users_paging_and_dedup(
    client: AsyncClient, fake_graph: None
) -> None:
    response = await client.get(f"{API}/user/entra/users")

    assert response.status_code == 200
    users = {u["name"]: u for u in response.json()}
    assert set(users) == {"Anna", "Bob"}
    assert users["Anna"]["groups"] == ["group-a", "group-b"]
    assert users["Bob"]["groups"] == ["group-a"]
    assert users["Anna"]["already_added"] is False


async def test_entra_users_single_group(client: AsyncClient, fake_graph: None) -> None:
    response = await client.get(f"{API}/user/entra/users", params={"group": "group-b"})

    assert response.status_code == 200
    assert [u["name"] for u in response.json()] == ["Anna"]


async def test_entra_users_group_not_configured(
    client: AsyncClient, fake_graph: None
) -> None:
    response = await client.get(f"{API}/user/entra/users", params={"group": "other"})

    assert response.status_code == 400


async def test_entra_users_group_not_found(
    client: AsyncClient, fake_graph: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config.ENTRA, "GROUPS", ["missing"])

    response = await client.get(f"{API}/user/entra/users")

    assert response.status_code == 404


async def test_add_entra_user(client: AsyncClient, fake_graph: None) -> None:
    response = await client.post(f"{API}/user/entra/{BOB}")

    assert response.status_code == 200

    users = (await client.get(f"{API}/user/entra/users")).json()
    assert {u["name"]: u["already_added"] for u in users} == {
        "Anna": False,
        "Bob": True,
    }

    new_user = next(
        u for u in (await client.get(f"{API}/user")).json() if u["oid"] == BOB
    )
    assert new_user["user_type"] == "entraId"
    assert new_user["role"]["role"] == "NoPermission"


async def test_add_entra_user_twice(client: AsyncClient, fake_graph: None) -> None:
    response = await client.post(f"{API}/user/entra/{BOB}")

    assert response.status_code == 409


async def test_add_entra_user_not_in_groups(
    client: AsyncClient, fake_graph: None
) -> None:
    response = await client.post(f"{API}/user/entra/{GROUP_A}")

    assert response.status_code == 404
