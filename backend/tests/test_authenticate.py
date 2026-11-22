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
from opnp4nb.models.jwt_model import JWTTokenBase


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


def _local_claims(**override) -> dict:
    claims = {
        "aud": config.LOCAL_TOKEN.AUDIENCE,
        "iss": config.LOCAL_TOKEN.ISS_LOCAL,
        "exp": int((datetime.now() + timedelta(hours=1)).timestamp()),
        "oid": str(uuid4()),
        "preferred_username": "x@example.com",
        "name": "X",
    }
    claims.update(override)
    return {k: v for k, v in claims.items() if v is not None}


def _verify_local(claims: dict, issuer: str | None = None):
    token = jwt.encode(
        claims, config.LOCAL_TOKEN.SECRET, algorithm=config.LOCAL_TOKEN.ALG
    )
    return authenticate.verify_signature(
        token,
        config.LOCAL_TOKEN.SECRET,
        [config.LOCAL_TOKEN.ALG],
        config.LOCAL_TOKEN.AUDIENCE,
        issuer or config.LOCAL_TOKEN.ISS_LOCAL,
    )


def test_valid_local_token_passes() -> None:
    assert _verify_local(_local_claims()).iss == config.LOCAL_TOKEN.ISS_LOCAL


def test_token_without_exp_is_rejected() -> None:
    with pytest.raises(WrongValueError):
        _verify_local(_local_claims(exp=None))


def test_wrong_issuer_is_rejected() -> None:
    with pytest.raises(WrongValueError):
        _verify_local(_local_claims(), issuer="someone-else")


def test_small_clock_skew_is_tolerated() -> None:
    expired = int((datetime.now() - timedelta(seconds=5)).timestamp())
    assert _verify_local(_local_claims(exp=expired))


def _entra_token(**extra) -> JWTTokenBase:
    return JWTTokenBase(
        aud="app",
        exp=1,
        iss="iss",
        oid=uuid4(),
        preferred_username="x@example.com",
        name="X",
        **extra,
    )


def test_entra_id_token_is_rejected() -> None:
    with pytest.raises(WrongValueError):
        authenticate.require_entra_access_token(_entra_token())


def test_entra_access_token_with_scp_or_roles_passes() -> None:
    authenticate.require_entra_access_token(_entra_token(scp="access"))
    authenticate.require_entra_access_token(_entra_token(roles=["admin"]))


def test_short_local_secret_fails_config_check() -> None:
    from opnp4nb.config import Settings, validate_config

    settings = Settings(LOCAL_TOKEN={"SECRET": "short"})
    assert any("LOCAL_TOKEN__SECRET" in e for e in validate_config(settings))


def test_empty_local_secret_fails_config_check() -> None:
    from opnp4nb.config import Settings, validate_config

    settings = Settings(LOCAL_LOGIN=True, LOCAL_TOKEN={"SECRET": ""})
    assert any("LOCAL_TOKEN__SECRET" in e for e in validate_config(settings))


def test_empty_local_secret_is_fine_without_local_login() -> None:
    from opnp4nb.config import Settings, validate_config

    settings = Settings(LOCAL_LOGIN=False, LOCAL_TOKEN={"SECRET": ""})
    assert not any("LOCAL_TOKEN__SECRET" in e for e in validate_config(settings))


@pytest.mark.asyncio(loop_scope="session")
async def test_config_json_uses_configured_scope(
    create_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The frontend gets the scope from /config.json, built from ENTRA__SCOPE_NAME."""
    monkeypatch.setattr(config.ENTRA, "SCOPE_NAME", "custom_scope")

    response = await create_client.get("/config.json")

    assert response.status_code == 200
    assert response.json()["scopes"] == [f"api://{config.ENTRA.APP_ID}/custom_scope"]


def test_missing_claim_is_named_in_error() -> None:
    claims = _local_claims(preferred_username=None)
    token = jwt.encode(
        claims, "irrelevant-secret-for-unverified-decode-00", algorithm="HS256"
    )

    with pytest.raises(WrongValueError, match="preferred_username"):
        authenticate.decode_token(token)


def test_v1_token_without_preferred_username_names_the_v1_cause() -> None:
    claims = _local_claims(preferred_username=None, iss=config.ENTRA.ISS_V1)
    token = jwt.encode(
        claims, "irrelevant-secret-for-unverified-decode-00", algorithm="HS256"
    )

    with pytest.raises(WrongValueError, match="accessTokenAcceptedVersion"):
        authenticate.decode_token(token)


def test_expired_token_is_named() -> None:
    expired = int((datetime.now() - timedelta(hours=1)).timestamp())
    with pytest.raises(WrongValueError, match="expired"):
        _verify_local(_local_claims(exp=expired))


def test_wrong_audience_shows_both_values() -> None:
    with pytest.raises(WrongValueError, match="other-aud.*expected local"):
        _verify_local(_local_claims(aud="other-aud"))


def test_wrong_issuer_shows_both_values() -> None:
    with pytest.raises(WrongValueError, match="iss local_token, expected someone-else"):
        _verify_local(_local_claims(), issuer="someone-else")


def test_wrong_signature_names_the_secret() -> None:
    token = jwt.encode(_local_claims(), "x" * 40, algorithm=config.LOCAL_TOKEN.ALG)
    with pytest.raises(WrongValueError, match="LOCAL_TOKEN__SECRET"):
        authenticate.verify_signature(
            token,
            config.LOCAL_TOKEN.SECRET,
            [config.LOCAL_TOKEN.ALG],
            config.LOCAL_TOKEN.AUDIENCE,
            config.LOCAL_TOKEN.ISS_LOCAL,
        )
