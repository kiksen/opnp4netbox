# Open security topics

Result of the review of `backend/opnp4nb/authenticate.py` (PyJWT checks).

The core checks are fine: the algorithms are pinned per branch, `exp` and `aud` are verified, and the issuer selects the branch from the signed payload. The unverified decode is only used to choose the branch.

## Refresh token accepted as access token

Status: implemented, not yet committed.

The local refresh token had the same `iss`, `aud` and key as the access token. `authenticate_user` therefore accepted it as Bearer token for 72 hours.

Solution:

- The refresh token has its own audience (`LOCAL_TOKEN.AUDIENCE_REFRESH`), so the access check rejects it.
- New endpoint `PUT /api/v1/login/refresh` reads the refresh cookie and issues a new access token.
- The cookie is only sent to `constants.REFRESH_PATH`.
- `LOCAL_TOKEN.COOKIE_SECURE` sets the secure flag of the cookie. Set it to `true` behind HTTPS.

Open:

- The frontend does not call the refresh endpoint yet.
- `LOCAL_TOKEN__COOKIE_SECURE` is not documented yet.
- Existing local sessions need one new login.

## Unknown key ID causes a 500 and a blocking fetch

`load_entra_signing_key` only catches `PyJWKClientConnectionError`. A token with `iss` of the Entra v2 issuer and an unknown `kid` raises `PyJWKClientError`, which results in a 500 instead of a 401.

PyJWT reloads the JWKS for an unknown `kid`. This is a synchronous HTTP call inside an async handler: it blocks the event loop and creates one outbound request per unauthenticated request.

Solution:

- Catch `PyJWKClientError` and return the authentication error.
- Move the key lookup into a thread or limit the number of reloads.

## ENTRA_LOGIN is not enforced

`authenticate_user` does not check `config.ENTRA_LOGIN`. With the flag off, Entra tokens are still accepted, and `PyJWKClient` is created at import time with the placeholder URL.

Solution: reject the Entra branch when `ENTRA_LOGIN` is off and create the key client lazily.

## User type is not compared with the token type

For an existing `oid`, the user is accepted even if `user_type` does not match the token type (Entra token for a local user and the other way round). The Entra `oid` cannot be chosen by an attacker, so the risk is low, but the check is one line.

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
