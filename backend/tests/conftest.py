"""Shared pytest fixtures (like Jest's setupFilesAfterEach + test helpers).

Fixtures = functions pytest runs for you and injects by NAME into test args:
    async def test_x(client, admin_token): ...   <- pytest calls the `client` and `admin_token` fixtures
"""

import os

# ---- Point the app at a separate TEST database, BEFORE importing anything from app ----
# Real env vars beat .env in pydantic-settings, so this overrides DATABASE_URL from .env.
TEST_DB = "ecom_test"
os.environ["DATABASE_URL"] = f"postgresql+asyncpg://ecom:ecom@localhost:5432/{TEST_DB}"
os.environ["RATE_LIMIT_ENABLED"] = "false"  # tests make many requests quickly
os.environ["DEBUG"] = "false"  # no SQL echo noise

import asyncpg  # noqa: E402
import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.core.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import UserRole  # noqa: E402
from app.schemas.user import UserCreate  # noqa: E402
from app.services import user_service  # noqa: E402

ADMIN = {"email": "admin@test.com", "password": "AdminPass123"}
CUSTOMER = {"email": "buyer@test.com", "password": "BuyerPass123"}


@pytest.fixture(scope="session")
def anyio_backend():
    # anyio's pytest plugin (installed with FastAPI) runs `async def` tests on asyncio.
    # Mark tests with @pytest.mark.anyio (done for the whole module via `pytestmark`).
    return "asyncio"


@pytest.fixture(scope="session", autouse=True)
async def create_test_database(anyio_backend):
    """Create the ecom_test database once, if it doesn't exist."""
    conn = await asyncpg.connect("postgresql://ecom:ecom@localhost:5432/postgres")
    try:
        exists = await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", TEST_DB)
        if not exists:
            await conn.execute(f'CREATE DATABASE "{TEST_DB}"')
    finally:
        await conn.close()


@pytest.fixture(autouse=True)
async def fresh_tables(create_test_database):
    """Every test starts with empty tables (create before, drop after)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)  # tables straight from the models, no Alembic
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()  # close pooled connections (each test has its own event loop)


@pytest.fixture
async def client():
    """HTTP client that calls the app in-process (no server running), like supertest(app)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def _login(client: AsyncClient, email: str, password: str) -> dict[str, str]:
    r = await client.post("/api/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
async def admin_headers(client) -> dict[str, str]:
    # Admins can't register through the API, so create one directly with the service
    async with SessionLocal() as db:
        await user_service.create_user(db, UserCreate(**ADMIN), role=UserRole.ADMIN)
    return await _login(client, **ADMIN)


@pytest.fixture
async def customer_headers(client) -> dict[str, str]:
    r = await client.post("/api/auth/register", json=CUSTOMER)
    assert r.status_code == 201, r.text
    return await _login(client, **CUSTOMER)
