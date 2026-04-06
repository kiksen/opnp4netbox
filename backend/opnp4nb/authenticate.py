import jwt
from cachetools import TTLCache
from fastapi import Depends, Header, Request
from jwt import PyJWK, PyJWKClient
from jwt.exceptions import PyJWTError
from pydantic import ValidationError
from rich import print as print
from sqlalchemy.orm import Session

from . import constants as C
from .config import config
from .crud import base as B
from .crud import user as U
from .database import get_db
from .exceptions import NotFoundError, WrongValueError
from .models import database_models as D
from .models import pydantic_models as P

entra_jwks_client = PyJWKClient(config.ENTRA.KEY_URL, cache_keys=True)
user_cache = TTLCache(maxsize=config.CACHE.USER_SIZE, ttl=config.CACHE.USER_TTL)


def get_token_string(authorization: str) -> str:
    """
    Remove Bearer from autzorization header
    """
    if authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ")
    else:
        raise NotFoundError("Bearer token not found!")

    return token


def decode_token(token_str: str) -> P.JWTTokenBase:
    """
    Checks if we have a valid token, but do not check signature.
    Decode the token. This is needed to get access to iss to check if what kind of token we have.
    """
    # decode token without check to determin token type (local / entra)
    try:
        decoded_token = jwt.decode(token_str, options={"verify_signature": False})

        # validate token against pydantic
        py_token = P.JWTTokenBase(**decoded_token)

    except PyJWTError as e:
        raise WrongValueError(f"unverified header -> JWT header validation {e}!")

    except ValidationError as e:
        raise WrongValueError(f"unverified header -> JWT header validation {e}!")

    return py_token


def verify_signature(
    token: str,
    secret: jwt.PyJWK | str,
    algorithm: str,
    audience: str,
    verbose: bool = False,
) -> P.JWTTokenBase:
    """
    validates the token using the key!
    Returns a Pydantic structure
    """
    try:
        decoded_token = jwt.decode(
            token, secret, algorithms=algorithm, audience=audience
        )

        decoded_token = P.JWTTokenBase(**decoded_token)

        if verbose:
            print(f"Verified valid token ! {decoded_token}")

    except PyJWTError as e:
        print(f"JWT error [red]{e}")
        raise WrongValueError(f"{e}")

    return decoded_token


def load_entra_signing_key(token_str: str, verbose: bool = False) -> PyJWK:
    """
    Load signing keys from Entra-AD. PyJWKCLient can be global!
    """
    try:
        # print("[yellow]Microsoft Token v2  :)")
        # start jwks_client to load entra ID keys

        entra_signing_key = entra_jwks_client.get_signing_key_from_jwt(token_str)

    except jwt.PyJWKClientConnectionError as e:
        raise NotFoundError(
            f"Trying to download keys from {config.ENTRA.KEY_URL} - {e}"
        )

    return entra_signing_key


def authenticate_user(
    request: Request, authorization: str = Header(), db: Session = Depends(get_db)
):

    verbose = True
    # token_type: C.UserType
    token_str = get_token_string(authorization)

    decoded_token = decode_token(token_str)

    # print(decode_token)

    if decoded_token.iss == config.ENTRA.ISS_V1:
        raise WrongValueError(
            "You got an entra v1 token (graph api), but you need an v2 identity token or a local token!"
        )

    elif decoded_token.iss == config.ENTRA.ISS_V2:
        secret = load_entra_signing_key(token_str, verbose=verbose)
        valid_token = verify_signature(
            token_str, secret, config.ENTRA.ALG, config.ENTRA.AUDIENCE
        )
        token_type = C.UserType.entra
    elif decoded_token.iss == config.LOCAL_TOKEN.ISS_LOCAL:
        valid_token = verify_signature(
            token_str,
            config.LOCAL_TOKEN.SECRET,
            config.LOCAL_TOKEN.ALG,
            config.LOCAL_TOKEN.AUDIENCE,
        )
        token_type = C.UserType.local

        # check if user exists, even if token is valid ?

    else:
        raise WrongValueError("Authentication failed. Wrong JWT token!")

    # ab hier ist ein gültiger Token vorhanden!
    # evtl. gibt es keinen User, entweder weil der Entra User noch nicht angelegt ist oder
    # wenn jemand das Secret für lokale Token geklaut hat und ein Token für einen nicht vorhanden User erzeugt hat..

    user = B.get_user_or_none(
        db,
        valid_token.oid,
        B.GetUserType.oid,
    )

    # we should never have a valid local token without a user!
    if token_type == C.UserType.local and not user:
        raise WrongValueError("This should never happend! Change your local secret!")

    # we have a valid entra token but no user yet
    if token_type == C.UserType.entra and not user:
        new_user = D.User(
            oid=valid_token.oid,
            name=valid_token.name,
            preferred_username=valid_token.preferred_username,
            user_type=token_type,
        )
        if verbose:
            print(f"[blue]Creating new etnra user[/blue] {new_user.preferred_username}")
        user = U.create_entra_user(db, new_user, verbose=verbose)

    if user:
        U.update_lastseen(db, user, verbose=verbose)

    # save token to sate object!
    request.state.token = valid_token

    return user
