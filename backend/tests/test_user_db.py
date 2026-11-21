"""
Tests für opnp4nb/crud/user.py – rein auf DB-Ebene, kein FastAPI-Client.
"""

from collections.abc import AsyncGenerator
from uuid import UUID

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from opnp4nb import constants as C
from opnp4nb.crud import base as B
from opnp4nb.crud import user as crud
from opnp4nb.exceptions import (
    AlreadyExistsError,
    ChangeError,
    NotFoundError,
    PermissionDeniedError,
)
from opnp4nb.models import database_models as D
from opnp4nb.models import pydantic_models as P

from .conftest import LocalTestSession

pytestmark = pytest.mark.asyncio(loop_scope="session")

# --------------------------------------------------------------------------- #
# Fixtures                                                                     #
# --------------------------------------------------------------------------- #


@pytest.fixture
async def fresh_user(db_session: AsyncSession) -> AsyncGenerator[D.User, None]:
    """Creates a local test-user via create_local_user, yields it, removes it."""
    new_user = P.NewUser(
        name="Fresh Test User",
        preferred_username="fresh.testuser@example.com",
        password_clear="test",
        role=C.UserRoles.NoPermission,
    )
    user = await crud.create_local_user(db_session, new_user)
    yield user
    try:
        await db_session.refresh(user)
        # clear site associations before deletion
        user.sites.clear()
        await db_session.commit()
        await db_session.delete(user)
        await db_session.commit()
    except Exception:
        await db_session.rollback()


@pytest.fixture
async def admin_user(db_session: AsyncSession) -> D.User:
    """Reads "Max.Adminmann@max.de" from DB."""
    q = select(D.User).where(D.User.preferred_username == "Max.Adminmann@max.de")
    return (await db_session.execute(q)).scalars().one()


@pytest.fixture
async def limited_user(db_session: AsyncSession) -> D.User:
    """Reads "Harald.User@Hirsch.it" from DB."""
    q = select(D.User).where(D.User.preferred_username == "Harald.User@hirsch.it")
    return (await db_session.execute(q)).scalars().one()


# --------------------------------------------------------------------------- #
# Tests                                                                        #
# --------------------------------------------------------------------------- #


async def test_get_all_users(db_session: AsyncSession) -> None:
    """get_all_users gibt ≥2 User zurück."""
    users: list[P.User] = await crud.get_all_users(db_session)
    assert len(users) >= 2


async def test_get_me(db_session: AsyncSession, admin_user: D.User) -> None:
    """get_me(admin.oid) → P.User mit korrektem preferred_username."""
    result: P.User = await crud.get_me(db_session, admin_user.oid)
    assert result is not None
    assert result.preferred_username == admin_user.preferred_username


async def test_get_me_not_found(db_session: AsyncSession) -> None:
    """Unbekannte OID → NotFoundError."""
    with pytest.raises(NotFoundError):
        await crud.get_me(db_session, UUID("00000000-0000-0000-0000-000000000000"))


async def test_update_lastseen(db_session: AsyncSession, fresh_user: D.User) -> None:
    """update_lastseen setzt last_seen auf jetzt oder neuer."""
    before = fresh_user.last_seen
    await crud.update_lastseen(db_session, fresh_user)
    assert fresh_user.last_seen >= before


async def test_create_local_user(db_session: AsyncSession) -> None:
    """Neuer User wird angelegt, preferred_username in DB lesbar."""
    new_user = P.NewUser(
        name="Create Test User",
        preferred_username="create.test@example.com",
        password_clear="test",
        role=C.UserRoles.NoPermission,
    )
    user = await crud.create_local_user(db_session, new_user)
    try:
        assert user is not None
        found: D.User | None = await B.get_user_or_none(
            db_session, "create.test@example.com", B.GetUserType.preferred_username
        )
        assert found is not None
        assert found.preferred_username == "create.test@example.com"
    finally:
        await db_session.delete(user)
        await db_session.commit()


async def test_create_local_user_duplicate(
    db_session: AsyncSession, fresh_user: D.User
) -> None:
    """Zweiter create_local_user mit gleichem Username → AlreadyExistsError."""
    duplicate = P.NewUser(
        name="Duplicate User",
        preferred_username="fresh.testuser@example.com",
        password_clear="test",
        role=C.UserRoles.NoPermission,
    )
    with pytest.raises(AlreadyExistsError):
        await crud.create_local_user(db_session, duplicate)


async def test_login_user_ok(db_session: AsyncSession, fresh_user: D.User) -> None:
    """login_user(username, "test") → P.LoginToken mit token."""
    login_data = P.LoginUser(
        preferred_username=fresh_user.preferred_username,
        password_clear="test",
    )
    token, _refresh = await crud.login_user(db_session, login_data)
    assert token is not None
    assert token.token  # non-empty string


async def test_login_user_wrong_password(
    db_session: AsyncSession, fresh_user: D.User
) -> None:
    """Falsches Passwort → PermissionDeniedError."""
    login_data = P.LoginUser(
        preferred_username=fresh_user.preferred_username,
        password_clear="wrong_password_xyz",
    )
    with pytest.raises(PermissionDeniedError):
        await crud.login_user(db_session, login_data)


async def test_refresh_local_token_ok(
    db_session: AsyncSession, fresh_user: D.User
) -> None:
    """A valid refresh token returns a new access token."""
    login_data = P.LoginUser(
        preferred_username=fresh_user.preferred_username, password_clear="test"
    )
    _token, refresh = await crud.login_user(db_session, login_data)

    new_token = await crud.refresh_local_token(db_session, refresh)
    assert new_token.token


async def test_refresh_local_token_missing(db_session: AsyncSession) -> None:
    with pytest.raises(PermissionDeniedError):
        await crud.refresh_local_token(db_session, None)


async def test_refresh_rejects_access_token(
    db_session: AsyncSession, fresh_user: D.User
) -> None:
    """The access token must not work as refresh token."""
    login_data = P.LoginUser(
        preferred_username=fresh_user.preferred_username, password_clear="test"
    )
    token, _refresh = await crud.login_user(db_session, login_data)

    with pytest.raises(PermissionDeniedError):
        await crud.refresh_local_token(db_session, token.token)


async def test_refresh_token_is_no_access_token(
    db_session: AsyncSession, fresh_user: D.User
) -> None:
    """The refresh token must not pass the access check (different audience)."""
    from opnp4nb.authenticate import verify_signature
    from opnp4nb.config import config
    from opnp4nb.exceptions import WrongValueError

    login_data = P.LoginUser(
        preferred_username=fresh_user.preferred_username, password_clear="test"
    )
    _token, refresh = await crud.login_user(db_session, login_data)

    with pytest.raises(WrongValueError):
        verify_signature(
            refresh,
            config.LOCAL_TOKEN.SECRET,
            [config.LOCAL_TOKEN.ALG],
            config.LOCAL_TOKEN.AUDIENCE,
        )


async def test_assign_user_to_site(
    db_session: AsyncSession, fresh_user: D.User
) -> None:
    """assign_user_to_site hängt Site an → User.sites enthält sie."""
    await crud.assign_user_to_site(db_session, fresh_user.id, "dahn")
    await db_session.refresh(fresh_user)
    assert any(s.slug == "dahn" for s in fresh_user.sites)


async def test_assign_user_to_site_duplicate(
    db_session: AsyncSession, fresh_user: D.User
) -> None:
    """Zweiter Aufruf mit gleicher Site → ChangeError."""
    await crud.assign_user_to_site(db_session, fresh_user.id, "dahn")
    with pytest.raises(ChangeError):
        await crud.assign_user_to_site(db_session, fresh_user.id, "dahn")


async def test_remove_site_from_user(
    db_session: AsyncSession, fresh_user: D.User
) -> None:
    """remove_site_from_user entfernt Site → User.sites kleiner."""
    await crud.assign_user_to_site(db_session, fresh_user.id, "dahn")
    await db_session.refresh(fresh_user)
    count_before = len(fresh_user.sites)

    await crud.remove_site_from_user(db_session, fresh_user.id, "dahn")
    await db_session.refresh(fresh_user)
    assert len(fresh_user.sites) < count_before
    assert not any(s.slug == "dahn" for s in fresh_user.sites)


async def test_remove_site_not_assigned(
    db_session: AsyncSession, fresh_user: D.User
) -> None:
    """Site nicht vorhanden → ChangeError."""
    with pytest.raises(ChangeError):
        await crud.remove_site_from_user(db_session, fresh_user.id, "dahn")


async def test_set_user_role_safe_self(
    db_session: AsyncSession, fresh_user: D.User
) -> None:
    """set_user_role_safe(me=user, user_to_change=user) → ChangeError."""
    # fresh_user has NoPermission; changing to Reloader (different role) triggers self-check
    with pytest.raises(ChangeError):
        await crud.set_user_role_safe(
            db_session,
            user_to_change=fresh_user,
            me=fresh_user,
            new_role=C.UserRoles.Reloader,
        )


async def test_delete_user(
    db_session: AsyncSession, fresh_user: D.User, admin_user: D.User
) -> None:
    """delete_user entfernt User, danach get_userX → NotFoundError."""
    username = fresh_user.preferred_username
    await crud.delete_user(db_session, me=admin_user, delete_user=fresh_user)
    with pytest.raises(NotFoundError):
        await B.get_userX(db_session, username, B.GetUserType.preferred_username)


async def test_delete_user_self(db_session: AsyncSession, fresh_user: D.User) -> None:
    """delete_user(me=user, delete_user=user) → ChangeError."""
    with pytest.raises(ChangeError):
        await crud.delete_user(db_session, me=fresh_user, delete_user=fresh_user)

    with pytest.raises(ChangeError):
        await crud.delete_user(db_session, me=fresh_user, delete_user=fresh_user)


async def test_create_entra_user_loses_race(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Zwei parallele Requests legen denselben Entra-User an (jeder mit eigener Session).
    Der Verlierer darf nicht am IntegrityError sterben, sondern muss den bereits
    angelegten User zurückgeben.
    """
    oid = UUID("11111111-2222-3333-4444-555555555555")
    username = "race.loser@example.com"

    # Gewinner des Rennens: eigene Session, committet vor uns
    async with LocalTestSession() as rival_session:
        role = await B.get_role(rival_session, C.UserRoles.NoPermission)
        rival = D.User(
            oid=oid,
            name="Race Winner",
            preferred_username=username,
            user_type=C.UserType.entra,
            role=role,
        )
        rival_session.add(rival)
        await rival_session.commit()
        rival_id = rival.id

    original_get_user_or_none = B.get_user_or_none
    calls = {"count": 0}

    async def stale_on_first_call(db: AsyncSession, where, id_type) -> D.User | None:
        """Erster Aufruf liefert None - simuliert den veralteten Snapshot in Prod."""
        calls["count"] += 1
        if calls["count"] == 1:
            return None
        return await original_get_user_or_none(db, where, id_type)

    monkeypatch.setattr(B, "get_user_or_none", stale_on_first_call)

    try:
        user = await crud.create_entra_user(
            db_session,
            D.User(
                oid=oid,
                name="Race Loser",
                preferred_username=username,
                user_type=C.UserType.entra,
            ),
        )
        assert user is not None
        assert user.id == rival_id
        # 1x blinder Check, 1x Re-Read nach dem rollback
        assert calls["count"] == 2
    finally:
        monkeypatch.undo()
        loser = await B.get_user_or_none(db_session, oid, B.GetUserType.oid)
        if loser:
            await db_session.delete(loser)
            await db_session.commit()


async def test_create_entra_user_username_conflict(
    db_session: AsyncSession, admin_user: D.User
) -> None:
    """
    Freie oid, aber preferred_username schon belegt → AlreadyExistsError (409)
    statt unbehandeltem IntegrityError (500).
    """
    with pytest.raises(AlreadyExistsError):
        await crud.create_entra_user(
            db_session,
            D.User(
                oid=UUID("99999999-8888-7777-6666-555555555555"),
                name="Impostor",
                preferred_username=admin_user.preferred_username,
                user_type=C.UserType.entra,
            ),
        )
