"""
Tests for opnp4nb/authenticate.py - the Entra key lookup, no network.
"""

import jwt
import pytest

from opnp4nb import authenticate
from opnp4nb.exceptions import NotFoundError, WrongValueError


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
