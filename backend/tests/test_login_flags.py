"""
Tests for ENTRA_LOGIN and LOCAL_LOGIN - a disabled login method is rejected by the API.
"""

from datetime import datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from httpx import AsyncClient

from opnp4nb.config import config

pytestmark = pytest.mark.asyncio(loop_scope="session")

API = "/api/v1"
LOGIN = {"preferred_username": "Max.Adminmann@max.de", "password_clear": "test"}


def forged_token(iss: str, aud: str) -> str:
    """Unsigned-by-Entra token, only the issuer matters for the flag check."""
    claims = {
        "aud": aud,
        "iss": iss,
        "exp": int((datetime.now() + timedelta(hours=1)).timestamp()),
        "oid": str(uuid4()),
        "preferred_username": "forged@example.com",
        "name": "Forged",
    }
    return jwt.encode(claims, "irrelevant", algorithm="HS256")


async def test_entra_token_rejected_when_entra_login_off(
    create_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config, "ENTRA_LOGIN", False)
    token = forged_token(config.ENTRA.ISS_V2, config.ENTRA.AUDIENCE)

    response = await create_client.get(
        f"{API}/user/me", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 400


async def test_local_token_rejected_when_local_login_off(
    create_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    login = await create_client.put(f"{API}/login", json=LOGIN)
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['token']}"}

    assert (
        await create_client.get(f"{API}/user/me", headers=headers)
    ).status_code == 200

    monkeypatch.setattr(config, "LOCAL_LOGIN", False)

    assert (
        await create_client.get(f"{API}/user/me", headers=headers)
    ).status_code == 400


async def test_login_endpoint_closed_when_local_login_off(
    create_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config, "LOCAL_LOGIN", False)

    response = await create_client.put(f"{API}/login", json=LOGIN)

    assert response.status_code == 403
