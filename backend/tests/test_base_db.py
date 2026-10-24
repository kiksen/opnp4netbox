"""
Tests für opnp4nb/crud/base.py – rein auf DB-Ebene, kein FastAPI-Client.
"""

import pytest
from sqlalchemy import select

from opnp4nb import constants as C
from opnp4nb.crud import base as B
from opnp4nb.exceptions import NotFoundError, PermissionDeniedError
from opnp4nb.models import database_models as D

pytestmark = pytest.mark.asyncio(loop_scope="session")

# --------------------------------------------------------------------------- #
# Fixtures                                                                     #
# --------------------------------------------------------------------------- #

DEVICE_UDI = "PID:BASE-TEST-MODEL,VID:V01,SN:REMOVED_SECRET_6"


@pytest.fixture
async def device(db_session):
    """Creates a temporary D.Device in the DB, yields it, removes it afterwards."""
    d = D.Device(
        udi=DEVICE_UDI,
        hostname="base-test-host",
        serial_number="REMOVED_SECRET_6",
        model_type="BASE-TEST-MODEL",
        ip_address="192.168.88.1",
        correlator="base-test-correlator",
        work=C.PnpWork.BACKOFF,
        work_status=C.PnpWorkStatus.WAITING,
    )
    db_session.add(d)
    await db_session.commit()
    yield d
    try:
        await db_session.refresh(d)
        await db_session.delete(d)
        await db_session.commit()
    except Exception:
        await db_session.rollback()


@pytest.fixture
async def admin_user(db_session):
    """Reads the admin test-user that setup_db creates."""
    q = select(D.User).where(D.User.preferred_username == "Max.Adminmann@max.de")
    return (await db_session.execute(q)).scalars().one()


@pytest.fixture
async def limited_user(db_session):
    """Reads the limited (non-admin) test-user that setup_db creates."""
    q = select(D.User).where(D.User.preferred_username == "Harald.User@hirsch.it")
    return (await db_session.execute(q)).scalars().one()


# --------------------------------------------------------------------------- #
# Tests – get_site                                                             #
# --------------------------------------------------------------------------- #


async def test_get_site_found(db_session):
    """get_site("dahn") → korrekte Site."""
    site = await B.get_site(db_session, "dahn")
    assert site is not None
    assert site.slug == "dahn"


async def test_get_site_not_found(db_session):
    """get_site("ghost") → NotFoundError."""
    with pytest.raises(NotFoundError):
        await B.get_site(db_session, "ghost")


# --------------------------------------------------------------------------- #
# Tests – get_user_or_none / get_userX                                        #
# --------------------------------------------------------------------------- #


async def test_get_user_or_none_by_username(db_session):
    """get_user_or_none mit preferred_username → User."""
    user = await B.get_user_or_none(
        db_session, "Max.Adminmann@max.de", B.GetUserType.preferred_username
    )
    assert user is not None
    assert user.preferred_username == "Max.Adminmann@max.de"


async def test_get_user_or_none_missing(db_session):
    """Unbekannter Username → None."""
    user = await B.get_user_or_none(
        db_session, "nobody@nowhere.com", B.GetUserType.preferred_username
    )
    assert user is None


async def test_get_userX_found(db_session):
    """get_userX mit preferred_username → User."""
    user = await B.get_userX(
        db_session, "Max.Adminmann@max.de", B.GetUserType.preferred_username
    )
    assert user is not None
    assert user.preferred_username == "Max.Adminmann@max.de"


async def test_get_userX_not_found(db_session):
    """Unbekannter Username → NotFoundError."""
    with pytest.raises(NotFoundError):
        await B.get_userX(
            db_session, "ghost@nowhere.com", B.GetUserType.preferred_username
        )


# --------------------------------------------------------------------------- #
# Tests – get_device / get_device_byUDI                                       #
# --------------------------------------------------------------------------- #


async def test_get_device_found(db_session, device):
    """get_device(device.id) → korrekt."""
    found = await B.get_device(db_session, device.id)
    assert found.id == device.id
    assert found.udi == DEVICE_UDI


async def test_get_device_not_found(db_session):
    """id=999999 → NotFoundError."""
    with pytest.raises(NotFoundError):
        await B.get_device(db_session, 999999)


async def test_get_device_byUDI_found(db_session, device):
    """get_device_byUDI(device.udi) → korrekt."""
    found = await B.get_device_byUDI(db_session, DEVICE_UDI)
    assert found.udi == DEVICE_UDI


async def test_get_device_byUDI_not_found(db_session):
    """Unbekannte UDI → NotFoundError."""
    with pytest.raises(NotFoundError):
        await B.get_device_byUDI(db_session, "PID:GHOST,VID:V99,SN:NOBODY")


# --------------------------------------------------------------------------- #
# Tests – get_role                                                            #
# --------------------------------------------------------------------------- #


async def test_get_role_found(db_session):
    """get_role(C.UserRoles.Admin) → D.Role."""
    role = await B.get_role(db_session, C.UserRoles.Admin)
    assert role is not None
    assert role.role == C.UserRoles.Admin


# --------------------------------------------------------------------------- #
# Tests – required_minimum_role / required_minimum_role2                                         #
# --------------------------------------------------------------------------- #


async def test_required_minimum_role_ok(db_session, admin_user):
    """Admin-User + C.UserRoles.Admin → User zurück."""
    result = B.required_minimum_role(db_session, admin_user, C.UserRoles.Admin)
    assert result is not None
    assert result.id == admin_user.id


async def test_required_minimum_role_denied(db_session, limited_user):
    """NetboxConfig-User + C.UserRoles.Admin → PermissionDeniedError."""
    with pytest.raises(PermissionDeniedError):
        B.required_minimum_role(db_session, limited_user, C.UserRoles.Admin)


# --------------------------------------------------------------------------- #
# Tests – require_site_slug / require_site                                     #
# --------------------------------------------------------------------------- #


async def test_require_site_slug_admin(db_session, admin_user):
    """Admin + beliebiger slug → kein Fehler."""
    B.require_site_slug("any-slug-at-all", admin_user)  # must not raise


async def test_require_site_slug_denied(db_session, limited_user):
    """Harald ohne Site "ghost" → PermissionDeniedError."""
    with pytest.raises(PermissionDeniedError):
        B.require_site_slug("ghost", limited_user)


async def test_require_site_admin(db_session, admin_user):
    """Admin + beliebige Site → kein Fehler."""
    site = await B.get_site(db_session, "dahn")
    B.require_site(site, admin_user)  # must not raise


# --------------------------------------------------------------------------- #
# Tests – require_flow                                                         #
# --------------------------------------------------------------------------- #


class _FakeUser:
    """Duck-typed user: require_flow only reads user.role.role and the username."""

    preferred_username = "fake@test.com"

    def __init__(self, role: C.UserRoles):
        self.role = type("R", (), {"role": role})()


def test_require_flow_ok_for_admin():
    B.require_flow(C.FlowName.NETBOX_CONFIG, _FakeUser(C.UserRoles.Admin))


def test_require_flow_min_role_boundary():
    B.require_flow(C.FlowName.RELOAD, _FakeUser(C.UserRoles.Reloader))
    with pytest.raises(PermissionDeniedError):
        B.require_flow(C.FlowName.GET_RUNNING, _FakeUser(C.UserRoles.Reloader))


def test_require_flow_denied_for_no_permission():
    with pytest.raises(PermissionDeniedError):
        B.require_flow(C.FlowName.RELOAD, _FakeUser(C.UserRoles.NoPermission))


def test_require_flow_system_flow_denied_even_for_admin():
    assert C.FLOWS[C.FlowName.DAY0].min_role is None
    with pytest.raises(PermissionDeniedError):
        B.require_flow(C.FlowName.DAY0, _FakeUser(C.UserRoles.Admin))


def test_user_may_start_flow():
    reloader = _FakeUser(C.UserRoles.Reloader)
    assert B.user_may_start_flow(C.FlowName.RELOAD, reloader)
    assert not B.user_may_start_flow(C.FlowName.GET_RUNNING, reloader)
    assert not B.user_may_start_flow(C.FlowName.DAY0, _FakeUser(C.UserRoles.Admin))
