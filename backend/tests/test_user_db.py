"""
Tests für opnp4nb/crud/user.py – rein auf DB-Ebene, kein FastAPI-Client.
"""

from collections.abc import Generator

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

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

# --------------------------------------------------------------------------- #
# Fixtures                                                                     #
# --------------------------------------------------------------------------- #


@pytest.fixture
def fresh_user(db_session: Session) -> Generator[D.User, None, None]:
    """Creates a local test-user via create_local_user, yields it, removes it."""
    new_user = P.NewUser(
        name="Fresh Test User",
        preferred_username="fresh.testuser@example.com",
        password_clear="test",
        role=C.UserRoles.NoPermission,
    )
    user = crud.create_local_user(db_session, new_user)
    yield user
    try:
        db_session.refresh(user)
        # clear site associations before deletion
        user.sites.clear()
        db_session.commit()
        db_session.delete(user)
        db_session.commit()
    except Exception:
        db_session.rollback()


@pytest.fixture
def admin_user(db_session: Session) -> D.User:
    """Reads "Max.Adminmann@max.de" from DB."""
    q = select(D.User).where(D.User.preferred_username == "Max.Adminmann@max.de")
    return db_session.scalars(q).one()


@pytest.fixture
def limited_user(db_session: Session) -> D.User:
    """Reads "Harald.User@Hirsch.it" from DB."""
    q = select(D.User).where(D.User.preferred_username == "Harald.User@hirsch.it")
    return db_session.scalars(q).one()


# --------------------------------------------------------------------------- #
# Tests                                                                        #
# --------------------------------------------------------------------------- #


def test_get_all_users(db_session: Session) -> None:
    """get_all_users gibt ≥2 User zurück."""
    users: list[P.User] = crud.get_all_users(db_session)
    assert len(users) >= 2


def test_get_me(db_session: Session, admin_user: D.User) -> None:
    """get_me(admin.oid) → P.User mit korrektem preferred_username."""
    result: P.User = crud.get_me(db_session, admin_user.oid)
    assert result is not None
    assert result.preferred_username == admin_user.preferred_username


def test_get_me_not_found(db_session: Session) -> None:
    """Unbekannte OID → NotFoundError."""
    with pytest.raises(NotFoundError):
        crud.get_me(db_session, "00000000-0000-0000-0000-000000000000")


def test_update_lastseen(db_session: Session, fresh_user: D.User) -> None:
    """update_lastseen setzt last_seen auf jetzt oder neuer."""
    before = fresh_user.last_seen
    crud.update_lastseen(db_session, fresh_user)
    assert fresh_user.last_seen >= before


def test_create_local_user(db_session: Session) -> None:
    """Neuer User wird angelegt, preferred_username in DB lesbar."""
    new_user = P.NewUser(
        name="Create Test User",
        preferred_username="create.test@example.com",
        password_clear="test",
        role=C.UserRoles.NoPermission,
    )
    user = crud.create_local_user(db_session, new_user)
    try:
        assert user is not None
        found: D.User | None = B.get_user_or_none(
            db_session, "create.test@example.com", B.GetUserType.preferred_username
        )
        assert found is not None
        assert found.preferred_username == "create.test@example.com"
    finally:
        db_session.delete(user)
        db_session.commit()


def test_create_local_user_duplicate(db_session: Session, fresh_user: D.User) -> None:
    """Zweiter create_local_user mit gleichem Username → AlreadyExistsError."""
    duplicate = P.NewUser(
        name="Duplicate User",
        preferred_username="fresh.testuser@example.com",
        password_clear="test",
        role=C.UserRoles.NoPermission,
    )
    with pytest.raises(AlreadyExistsError):
        crud.create_local_user(db_session, duplicate)


def test_login_user_ok(db_session: Session, fresh_user: D.User) -> None:
    """login_user(username, "test") → P.LoginToken mit token."""
    login_data = P.LoginUser(
        preferred_username=fresh_user.preferred_username,
        password_clear="test",
    )
    token: P.LoginToken = crud.login_user(db_session, login_data)
    assert token is not None
    assert token.token  # non-empty string


def test_login_user_wrong_password(db_session: Session, fresh_user: D.User) -> None:
    """Falsches Passwort → PermissionDeniedError."""
    login_data = P.LoginUser(
        preferred_username=fresh_user.preferred_username,
        password_clear="wrong_password_xyz",
    )
    with pytest.raises(PermissionDeniedError):
        crud.login_user(db_session, login_data)


def test_assign_user_to_site(db_session: Session, fresh_user: D.User) -> None:
    """assign_user_to_site hängt Site an → User.sites enthält sie."""
    crud.assign_user_to_site(db_session, fresh_user.id, "dahn")
    db_session.refresh(fresh_user)
    assert any(s.slug == "dahn" for s in fresh_user.sites)


def test_assign_user_to_site_duplicate(db_session: Session, fresh_user: D.User) -> None:
    """Zweiter Aufruf mit gleicher Site → ChangeError."""
    crud.assign_user_to_site(db_session, fresh_user.id, "dahn")
    with pytest.raises(ChangeError):
        crud.assign_user_to_site(db_session, fresh_user.id, "dahn")


def test_remove_site_from_user(db_session: Session, fresh_user: D.User) -> None:
    """remove_site_from_user entfernt Site → User.sites kleiner."""
    crud.assign_user_to_site(db_session, fresh_user.id, "dahn")
    db_session.refresh(fresh_user)
    count_before = len(fresh_user.sites)

    crud.remove_site_from_user(db_session, fresh_user.id, "dahn")
    db_session.refresh(fresh_user)
    assert len(fresh_user.sites) < count_before
    assert not any(s.slug == "dahn" for s in fresh_user.sites)


def test_remove_site_not_assigned(db_session: Session, fresh_user: D.User) -> None:
    """Site nicht vorhanden → ChangeError."""
    with pytest.raises(ChangeError):
        crud.remove_site_from_user(db_session, fresh_user.id, "dahn")


def test_set_user_role_safe_self(db_session: Session, fresh_user: D.User) -> None:
    """set_user_role_safe(me=user, user_to_change=user) → ChangeError."""
    # fresh_user has NoPermission; changing to Reloader (different role) triggers self-check
    with pytest.raises(ChangeError):
        crud.set_user_role_safe(
            db_session,
            user_to_change=fresh_user,
            me=fresh_user,
            new_role=C.UserRoles.Reloader,
        )


def test_delete_user(
    db_session: Session, fresh_user: D.User, admin_user: D.User
) -> None:
    """delete_user entfernt User, danach get_userX → NotFoundError."""
    username = fresh_user.preferred_username
    crud.delete_user(db_session, me=admin_user, delete_user=fresh_user)
    with pytest.raises(NotFoundError):
        B.get_userX(db_session, username, B.GetUserType.preferred_username)


def test_delete_user_self(db_session: Session, fresh_user: D.User) -> None:
    """delete_user(me=user, delete_user=user) → ChangeError."""
    with pytest.raises(ChangeError):
        crud.delete_user(db_session, me=fresh_user, delete_user=fresh_user)

    with pytest.raises(ChangeError):
        crud.delete_user(db_session, me=fresh_user, delete_user=fresh_user)
