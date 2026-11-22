"""
Tests for opnp4nb/helper/entra_graph.py - members without readable properties.
"""

from uuid import uuid4

import pytest

from opnp4nb.config import config
from opnp4nb.helper import entra_graph
from opnp4nb.models import pydantic_models as P


@pytest.mark.asyncio(loop_scope="session")
async def test_member_without_properties_does_not_fail(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Graph returns only the id (None for the rest) without User.ReadBasic.All."""
    oid = str(uuid4())
    group = P.EntraGroup(id=uuid4(), name="opnp-admins")

    async def fake_get_group(client, name):
        return group

    async def fake_get_group_members(client, group_id):
        return [
            {"id": oid, "displayName": None, "userPrincipalName": None, "mail": None}
        ]

    monkeypatch.setattr(config.ENTRA, "GROUPS", ["opnp-admins"])
    monkeypatch.setattr(entra_graph, "get_group", fake_get_group)
    monkeypatch.setattr(entra_graph, "get_group_members", fake_get_group_members)

    users = await entra_graph.list_entra_users(set())

    assert len(users) == 1
    assert users[0].name == oid
    assert users[0].preferred_username == oid
