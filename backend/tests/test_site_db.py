"""
Tests für opnp4nb/crud/site.py – rein auf DB-Ebene, kein FastAPI-Client.
"""

import pytest
from sqlalchemy import select

from opnp4nb.crud import site as crud
from opnp4nb.exceptions import AlreadyExistsError
from opnp4nb.models import database_models as D

# --------------------------------------------------------------------------- #
# Fixtures                                                                     #
# --------------------------------------------------------------------------- #


@pytest.fixture
def fresh_site(db_session):
    """Creates a D.Site in the DB, yields it, removes it afterwards."""
    s = D.Site(slug="test-site-x", name="Test Site X")
    db_session.add(s)
    db_session.commit()
    yield s
    try:
        db_session.refresh(s)
        db_session.delete(s)
        db_session.commit()
    except Exception:
        db_session.rollback()


@pytest.fixture
def admin_user(db_session):
    """Reads the admin test-user that setup_db creates."""
    q = select(D.User).where(D.User.preferred_username == "Max.Adminmann@max.de")
    return db_session.scalars(q).one()


@pytest.fixture
def limited_user(db_session):
    """Reads the limited test-user that setup_db creates."""
    q = select(D.User).where(D.User.preferred_username == "Harald.User@hirsch.it")
    return db_session.scalars(q).one()


# --------------------------------------------------------------------------- #
# Tests                                                                        #
# --------------------------------------------------------------------------- #


def test_get_sites_all(db_session):
    """get_sites_all gibt ≥3 Sites zurück (dahn/gulli/bonn)."""
    sites = crud.get_sites_all(db_session)
    slugs = [s.slug for s in sites]
    assert len(sites) >= 3
    assert "dahn" in slugs
    assert "gulli" in slugs
    assert "bonn" in slugs


def test_exists_site_found(db_session):
    """exists_site("dahn") → D.Site, slug korrekt."""
    site = crud.exists_site(db_session, "dahn")
    assert site is not None
    assert site.slug == "dahn"


def test_exists_site_not_found(db_session):
    """exists_site("ghost") → None."""
    result = crud.exists_site(db_session, "ghost")
    assert result is None


def test_create_site(db_session):
    """create_site legt Site an, slug in DB lesbar."""
    new_site = D.Site(slug="pytest-create-site-001", name="Pytest Create Site")
    result = crud.create_site(db_session, new_site)
    assert result is not None

    found = crud.exists_site(db_session, "pytest-create-site-001")
    assert found is not None
    assert found.slug == "pytest-create-site-001"

    # cleanup
    db_session.delete(found)
    db_session.commit()


def test_create_site_duplicate(db_session, fresh_site):
    """Zweiter create_site-Aufruf mit gleichem slug → AlreadyExistsError."""
    duplicate = D.Site(slug="test-site-x")
    with pytest.raises(AlreadyExistsError):
        crud.create_site(db_session, duplicate)


def test_get_sites_for_user_admin(db_session, admin_user):
    """Admin bekommt alle Sites (Anzahl = get_sites_all)."""
    all_sites = crud.get_sites_all(db_session)
    user_sites = crud.get_sites_for_user(db_session, admin_user.oid)
    assert len(user_sites) == len(all_sites)


def test_get_sites_for_user_limited(db_session, limited_user):
    """Harald (non-admin) bekommt nur seine zugewiesenen Sites."""
    user_sites = crud.get_sites_for_user(db_session, limited_user.oid)
    expected_slugs = {s.slug for s in limited_user.sites}
    returned_slugs = {s.slug for s in user_sites}
    assert returned_slugs == expected_slugs
