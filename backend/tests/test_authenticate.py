"""
Tests for opnp4nb/authenticate.py - Entra key lookup (no network) and user type check.
"""

from datetime import datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from opnp4nb import authenticate
from opnp4nb.config import config
from opnp4nb.crud import user as crud
from opnp4nb.exceptions import NotFoundError, WrongValueError
from opnp4nb.models import database_models as D


class FailingJwksClient:
    def __init__(self, error: Exception) -> None:
        self.error = error

    def get_signing_key_from_jwt(self, token: str):
        raise self.error


def test_unknown_kid_is_auth_error(monkeypatch: pytest.MonkeyPatch) -> None:
    client = FailingJwksClient(jwt.PyJWKClientError("no key matches"))
    monkeypatch.setattr(authenticate, "entra_jwks_client", client)

    with pytest.raises(WrongValueError):
        authenticate.load_entra_signing_key("token")


def test_key_download_error_stays_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    client = FailingJwksClient(jwt.PyJWKClientConnectionError("download failed"))
    monkeypatch.setattr(authenticate, "entra_jwks_client", client)

    with pytest.raises(NotFoundError):
        authenticate.load_entra_signing_key("token")


@pytest.mark.asyncio(loop_scope="session")
async def test_local_token_rejected_for_entra_user(
    create_client: AsyncClient, db_session: AsyncSession
) -> None:
    """A valid local token must not log in an Entra user with the same oid."""
    entra_user = D.User(
        oid=uuid4(),
        name="Entra Only",
        preferred_username="entra.only@example.com",
    )
    await crud.create_entra_user(db_session, entra_user)

    claims = {
        "aud": config.LOCAL_TOKEN.AUDIENCE,
        "iss": config.LOCAL_TOKEN.ISS_LOCAL,
        "exp": int((datetime.now() + timedelta(hours=1)).timestamp()),
        "oid": str(entra_user.oid),
        "preferred_username": entra_user.preferred_username,
        "name": entra_user.name,
    }
    token = jwt.encode(
        claims, config.LOCAL_TOKEN.SECRET, algorithm=config.LOCAL_TOKEN.ALG
    )

    response = await create_client.get(
        "/api/v1/user/me", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 400
