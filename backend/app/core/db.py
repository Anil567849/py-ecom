from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

# ENGINE = the connection pool (like `new Pool()` in pg, or the Prisma client).
# Create it once per app. echo=True prints every SQL query, which is handy while learning.
engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,  # checks a connection is alive before using it
)

# SESSION FACTORY: each request gets its own session (a "unit of work" / transaction scope).
# expire_on_commit=False keeps objects usable after commit (needed for async: no lazy reloads).
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Parent class for all ORM models (step 4). Alembic reads Base.metadata to find tables."""


# DEPENDENCY: FastAPI calls this per request, injects the session, and runs the code
# after `yield` once the response is done. Like Express middleware that attaches
# req.db and cleans up in a `finally`.
async def get_db() -> AsyncGenerator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
        # leaving the `async with` block closes the session and returns the connection to the pool
