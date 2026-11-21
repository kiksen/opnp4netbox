# Open security topics

Result of the review of `backend/opnp4nb/authenticate.py` (PyJWT checks).

The core checks are fine: the algorithms are pinned per branch, `exp` and `aud` are verified, and the issuer selects the branch from the signed payload. The unverified decode is only used to choose the branch.

## Refresh token accepted as access token

Status: solved by removal.

The local refresh token had the same `iss`, `aud` and key as the access token, so `authenticate_user` accepted it as Bearer token for 72 hours. No endpoint used it.

The local refresh token and its cookie were removed. `PUT /api/v1/login` returns only the access token (8 hours). After expiry the user logs in again. Entra sessions are not affected, MSAL renews them on its own.

## Unknown key ID causes a 500 and a blocking fetch

Status: solved.

`load_entra_signing_key` only caught `PyJWKClientConnectionError`. A token with the Entra v2 issuer and an unknown `kid` raised `PyJWKClientError`, which resulted in a 500 instead of a 401.

PyJWT reloads the JWKS for an unknown `kid` at most once per 30 seconds (cooldown). The reload is a synchronous HTTP call and blocked the event loop.

Solution:

- `PyJWTError` is caught and returned as the authentication error.
- The key lookup runs in a thread (`asyncio.to_thread`).

## ENTRA_LOGIN is not enforced

Status: solved.

`authenticate_user` did not check `config.ENTRA_LOGIN` (and not `LOCAL_LOGIN`). The flags only hid the buttons in the frontend, tokens of a disabled method were still accepted and `PUT /api/v1/login` still issued local tokens.

Solution:

- Both flags are part of the branch conditions in `authenticate_user`, a disabled method ends in the authentication error.
- `PUT /api/v1/login` returns 403 when `LOCAL_LOGIN` is off.
- The configuration check fails if both flags are off.
- `PyJWKClient` stays created at import time, the constructor does no network access.

## User type is not compared with the token type

Status: solved.

For an existing `oid`, the user was accepted even if `user_type` did not match the token type (Entra token for a local user and the other way round).

`authenticate_user` now rejects the token with the authentication error if `user.user_type` differs from the login method of the token.

## Entra token type is not checked

An ID token of the same app (`aud` equal to `APP_ID`) passes the check. `ver`, `scp` and `roles` are not verified.

## Missing defense in depth

- No `issuer=` argument in `jwt.decode`.
- No `options={"require": ["exp", "iss", "aud"]}` in the verification.
- No `leeway` for clock skew.
- No minimum length for a configured local secret.

## Local secret per process

The default `LOCAL_TOKEN.SECRET` is generated with `secrets.token_hex(32)` at every start. With several workers or after a restart, local tokens become invalid unless `LOCAL_TOKEN__SECRET` is set. This is a functional issue, not a security issue.

## Unhandled validation error

`verify_signature` creates `JWTTokenBase` inside the `try` block but only catches `PyJWTError`, not `ValidationError`. It is practically unreachable because `decode_token` validates the same payload before.
