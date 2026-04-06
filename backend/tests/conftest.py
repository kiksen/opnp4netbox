import logging
import textwrap
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from opnp4nb import config as config
from opnp4nb import database as database
from opnp4nb.main import app
from opnp4nb.models.database_models import Base

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Test-Datenbank
DB_URL = "sqlite:///./opnp4nb/database/pytest.db"

engine = create_engine(DB_URL, connect_args={"check_same_thread": False})
LocalTestSession = sessionmaker(bind=engine, autocommit=False, expire_on_commit=False)

print(config.GLOBAL_BASE_DIR)


@pytest.fixture(scope="session", autouse=True)
def setup_db() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = LocalTestSession()
    database.create_db_and_tables(session, engine, drop_tables=True)
    database.create_test_user(session)


@pytest.fixture(scope="session")
def db_session() -> Generator[Session, None, None]:

    session = LocalTestSession()
    logger.info("db_dession.. gleich yield...")

    yield session
    logger.info("Session zu, Affe tot!")
    session.close()


# @asynccontextmanager
# async def test_lifespan(app):
#     print("TEST startup")
#     app.state.testing = True
#     yield
#     print("TEST shutdown")


@pytest.fixture(scope="session")
def create_client(db_session: Session) -> Generator[TestClient, None, None]:
    """Erzeuge einmalig den FastAPI TestClient."""

    # app.router.lifespan_context = test_lifespan
    def override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[database.get_db] = override_get_db

    with TestClient(app) as cl:
        yield cl


@pytest.fixture(scope="session")
def client(create_client: TestClient) -> TestClient:
    """Meldet sich an und gibt einen authentifizierten Client zurück."""
    login_data = {
        "preferred_username": "Max.Adminmann@max.de",
        "password_clear": "test",
    }
    response = create_client.put("/login/", json=login_data)

    assert response.status_code == 200, f"Login failed: {response.text}"

    assert response.json().get("token") is not None, "no token found in login response"

    token = response.json().get("token")
    token_text = textwrap.shorten(token, width=30, placeholder="...")

    logger.info(f"Login successfull {token_text}")

    create_client.headers.update({"Authorization": f"Bearer {token}"})
    return create_client


@pytest.fixture(scope="session", autouse=True)
def setup_logging() -> None:
    """Richte Logging für alle Tests einmalig ein."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    logger = logging.getLogger("tests")

    # optional: yield, falls du nachher aufräumen willst
    # yield
    # logger.info("🏁 Test session finished")
