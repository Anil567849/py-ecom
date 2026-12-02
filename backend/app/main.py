from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import engine, get_db
from app.core.exceptions import register_exception_handlers
from app.routers import auth, products


# LIFESPAN: code before `yield` runs at startup, code after it at shutdown.
# Like doing `await db.connect()` before `app.listen()` and cleanup on SIGTERM.
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.connect() as conn:  # fail fast if the DB is unreachable
        await conn.execute(text("SELECT 1"))
    print("✅ Database connected")
    yield
    await engine.dispose()  # close all pooled connections
    print("👋 Database pool closed")


# Like `const app = express()`.
# FastAPI builds OpenAPI docs automatically: /docs (Swagger) and /redoc.
app = FastAPI(title=settings.app_name, debug=settings.debug, lifespan=lifespan)

register_exception_handlers(app)

# Like `app.use("/api", productsRouter)`
app.include_router(auth.router, prefix="/api")
app.include_router(products.router, prefix="/api")


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    # Return a dict and FastAPI serializes it to JSON (like res.json()).
    return {"status": "ok"}


# Depends(get_db) = dependency injection: FastAPI calls get_db(), passes the session in,
# and closes it after the response.
@app.get("/health/db", tags=["health"])
async def health_db(db: Annotated[AsyncSession, Depends(get_db)]) -> dict[str, str]:
    version = (await db.execute(text("SELECT version()"))).scalar_one()
    return {"status": "ok", "postgres": version.split(",")[0]}
