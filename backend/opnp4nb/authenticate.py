import asyncio

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWK, PyJWKClient
from jwt.exceptions import PyJWKClientConnectionError, PyJWTError
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from . import constants as C
from .config import config
from .crud import base as B
from .crud import user as U
from .dependencies import get_db
from .exceptions import NotFoundError, WrongValueError
from .helper.logging_config import logger
from .helper.print import print as print
from .messages import MSG
from .models import database_models as D
from .models.jwt_model import JWTTokenBase

entra_jwks_client = PyJWKClient(config.ENTRA.KEY_URL, cache_keys=True)
http_bearer = HTTPBearer()


def decode_token(token_str: str) -> JWTTokenBase:
    """
    Checks if we have a valid token, but do not check signature.
    Decode the token. This is needed to get access to iss to check if what kind of token we have.
    """
    # decode token without check to determin token type (local / entra)
    try:
        decoded_token = jwt.decode(
            token_str,
            options={
                "verify_signature": False,
                "verify_exp": False,
                "verify_aud": False,
            },
            algorithms=[config.LOCAL_TOKEN.ALG, config.ENTRA.ALG],
        )

        # validate token against pydantic
        py_token = JWTTokenBase(**decoded_token)

    except (PyJWTError, ValidationError) as e:
        logger.warning("JWT unverfication failed %s", e)
        raise WrongValueError(MSG.AUTH.AUTH_FAILED)

    return py_token


def verify_signature(
    token: str,
    secret: jwt.PyJWK | str,
    algorithm: list[str],
    audience: str,
    verbose: bool = False,
) -> JWTTokenBase:
    """
    validates the token using the key!
    Returns a Pydantic structure
    """
    try:
        decoded_token = jwt.decode(
            token, secret, algorithms=algorithm, audience=audience
        )

        decoded_token = JWTTokenBase(**decoded_token)

        if verbose:
            print(MSG.AUTH.TOKEN_VALID.format(decoded_token=decoded_token))

    except PyJWTError as e:
        logger.warning(f"JWT verification failed {e}")
        raise WrongValueError(MSG.AUTH.AUTH_FAILED)

    return decoded_token


def load_entra_signing_key(token_str: str, verbose: bool = False) -> PyJWK:
    """
    Load signing keys from Entra-AD. PyJWKCLient can be global!
    """
    try:
        entra_signing_key = entra_jwks_client.get_signing_key_from_jwt(token_str)

    except PyJWKClientConnectionError as e:
        raise NotFoundError(
            MSG.AUTH.KEY_DOWNLOAD_ERROR.format(key_url=config.ENTRA.KEY_URL, error=e)
        )
    except PyJWTError as e:
        # e.g. unknown or missing kid
        logger.warning("Entra signing key lookup failed %s", e)
        raise WrongValueError(MSG.AUTH.AUTH_FAILED)

    return entra_signing_key


async def authenticate_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(http_bearer),
    db: AsyncSession = Depends(get_db),
):
    verbose = False
    token_str = credentials.credentials

    decoded_token = decode_token(token_str)

    # The issuer (unverified at this point) only selects the branch, the signature is
    # verified inside the branch. The login flags are part of the conditions: a disabled
    # method does not match and ends in the final else with the same error as an
    # unknown issuer, so the API rejects it and the frontend is not the only guard.
    if decoded_token.iss == config.ENTRA.ISS_V1:
        raise WrongValueError(MSG.AUTH.ENTRA_V1_TOKEN)

    # Entra token, only if ENTRA_LOGIN is on
    elif config.ENTRA_LOGIN and decoded_token.iss == config.ENTRA.ISS_V2:
        # the key download is a blocking call, keep it away from the event loop
        secret = await asyncio.to_thread(
            load_entra_signing_key, token_str, verbose=verbose
        )
        valid_token = verify_signature(
            token_str, secret, [config.ENTRA.ALG], config.ENTRA.AUDIENCE
        )
        token_type = C.UserType.entra

    # local token, only if LOCAL_LOGIN is on
    elif config.LOCAL_LOGIN and decoded_token.iss == config.LOCAL_TOKEN.ISS_LOCAL:
        valid_token = verify_signature(
            token_str,
            config.LOCAL_TOKEN.SECRET,
            [config.LOCAL_TOKEN.ALG],
            config.LOCAL_TOKEN.AUDIENCE,
        )
        token_type = C.UserType.local

        # check if user exists, even if token is valid ?

    # unknown issuer or the login method of the token is disabled
    else:
        raise WrongValueError(MSG.AUTH.AUTH_FAILED)

    # ab hier ist ein gültiger Token vorhanden!
    # evtl. gibt es keinen User, entweder weil der Entra User noch nicht angelegt ist oder
    # wenn jemand das Secret für lokale Token geklaut hat und ein Token für einen nicht vorhanden User erzeugt hat..

    user = await B.get_user_or_none(
        db,
        valid_token.oid,
        B.GetUserType.oid,
    )

    # an oid is only valid for the login method of its own user
    if user and user.user_type != token_type:
        raise WrongValueError(MSG.AUTH.AUTH_FAILED)

    # we should never have a valid local token without a user!
    if token_type == C.UserType.local and not user:
        raise WrongValueError(MSG.AUTH.LOCAL_SECRET_ERROR)

    # we have a valid entra token but no user yet
    if token_type == C.UserType.entra and not user:
        new_user = D.User(
            oid=valid_token.oid,
            name=valid_token.name,
            preferred_username=valid_token.preferred_username,
            user_type=token_type,
        )
        logger.info(
            MSG.AUTH.CREATING_ENTRA_USER.format(username=new_user.preferred_username)
        )
        user = await U.create_entra_user(db, new_user, verbose=verbose)

    if user:
        await U.update_lastseen(db, user, verbose=verbose)

    # save token to sate object!
    request.state.token = valid_token

    return user
