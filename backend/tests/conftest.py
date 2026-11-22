import logging
import os
import textwrap
from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# the secret has no default, tests must not depend on a developer .env
os.environ.setdefault(
    "LOCAL_TOKEN__SECRET",
    "test-secret-for-local-tokens-0123456789-0123456789-0123456789",
)

from opnp4nb import config as config  # noqa: E402
from opnp4nb import database as database
from opnp4nb import dependencies as dependencies
from opnp4nb.main import app

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Test-Datenbank (async)
DB_URL = "sqlite+aiosqlite:///./opnp4nb/database/pytest.db"

engine = create_async_engine(DB_URL)
LocalTestSession = async_sessionmaker(
    bind=engine, class_=AsyncSession, autocommit=False, expire_on_commit=False
)


# SQLite erzwingt Fremdschlüssel (und damit ON DELETE CASCADE) nur, wenn pro
# Verbindung "PRAGMA foreign_keys=ON" gesetzt ist. In Prod (MySQL/InnoDB) greift
# die Cascade ohnehin -> so verhält sich die Test-DB wie Produktion.
@event.listens_for(engine.sync_engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


print(config.GLOBAL_BASE_DIR)


@pytest.fixture(scope="session", autouse=True)
async def setup_db() -> None:
    # create_db_and_tables erledigt drop+create+seed und schließt die Session am Ende.
    async with LocalTestSession() as session:
        await database.create_db_and_tables(session, engine, drop_tables=True)
    # frische Session, da create_db_and_tables die vorige geschlossen hat
    async with LocalTestSession() as session:
        await database.create_test_data(session)


@pytest.fixture(scope="session")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with LocalTestSession() as session:
        logger.info("db_session.. gleich yield...")
        yield session
        logger.info("Session zu, Affe tot!")


@pytest.fixture(scope="session")
async def create_client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Erzeuge einmalig den async FastAPI Client (ohne Lifespan)."""

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[dependencies.get_db] = override_get_db
    # Routen mit get_inventory_adapter-Abhängigkeit hängen an app.state.nb (app.state.nb),
    # das ohne Lifespan nicht existiert -> stubben.
    app.dependency_overrides[dependencies.get_inventory_adapter] = lambda: object()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as cl:
        yield cl

    app.dependency_overrides.clear()


@pytest.fixture(scope="session")
async def client(create_client: AsyncClient) -> AsyncClient:
    """Meldet sich an und gibt einen authentifizierten Client zurück."""
    login_data = {
        "preferred_username": "Max.Adminmann@max.de",
        "password_clear": "test",
    }
    response = await create_client.put("/api/v1/login", json=login_data)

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
