import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.core.db import engine
from app.core.deps import DbSession
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.core.rate_limit import setup_rate_limit
from app.middleware.request_context import RequestContextMiddleware
from app.routers import auth, orders, products

setup_logging(settings.debug)
logger = logging.getLogger("app")


# LIFESPAN: code before `yield` runs at startup, code after it at shutdown.
# Like doing `await db.connect()` before `app.listen()` and cleanup on SIGTERM.
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.connect() as conn:  # fail fast if the DB is unreachable
        await conn.execute(text("SELECT 1"))
    logger.info("✅ Database connected")
    yield
    await engine.dispose()  # close all pooled connections
    logger.info("👋 Database pool closed")


# Like `const app = express()`.
# FastAPI builds OpenAPI docs automatically: /docs (Swagger) and /redoc.
app = FastAPI(title=settings.app_name, debug=settings.debug, lifespan=lifespan)

# ---------- Middleware ----------
# ORDER MATTERS, and it's the reverse of Express: the LAST one added is the OUTERMOST
# (runs first on the way in, last on the way out). Request flow here:
#
#   request -> CORS -> GZip -> RequestContext -> RateLimit -> route -> ... -> response
#
# CORS is outermost, so even error responses (401, 429, 500...) get CORS headers;
# otherwise the browser hides the real error behind a confusing "CORS error".
# RateLimit is innermost, so blocked (429) requests are still logged with a request id.
setup_rate_limit(app)  # global per-IP limit middleware + 429 handler for per-route limits
app.add_middleware(RequestContextMiddleware)
app.add_middleware(GZipMiddleware, minimum_size=1000)  # compress responses larger than 1KB
app.add_middleware(
    CORSMiddleware,  # like the `cors` npm package
    allow_origins=settings.cors_origins,  # exact origins; never "*" together with credentials
    allow_credentials=True,  # allow cookies / Authorization header from the browser
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "X-Process-Time"],  # let frontend JS read these headers
)

register_exception_handlers(app)

# Like `app.use("/api", productsRouter)`
app.include_router(auth.router, prefix="/api")
app.include_router(products.router, prefix="/api")
app.include_router(orders.router, prefix="/api")


@app.get("/health", tags=["health"])  # exempt from the global rate limit (see core/rate_limit.py)
async def health() -> dict[str, str]:
    # Return a dict and FastAPI serializes it to JSON (like res.json()).
    return {"status": "ok"}


@app.get("/health/db", tags=["health"])
async def health_db(db: DbSession) -> dict[str, str]:
    version = (await db.execute(text("SELECT version()"))).scalar_one()
    return {"status": "ok", "postgres": version.split(",")[0]}
