"""Rate limiting (like express-rate-limit). Two levels:

  1. GLOBAL: every request, per IP  -> GlobalRateLimitMiddleware (app/middleware/rate_limit.py)
  2. PER ROUTE: stricter limits     -> slowapi's @limiter.limit("5/minute") on the route

A request to /api/auth/login counts against BOTH (global 100/minute AND login 5/minute).

Limit strings: "5/minute", "100/hour", "10/second", or several: "5/minute;50/hour".
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.core.config import settings
from app.middleware.rate_limit import GlobalRateLimitMiddleware

# Per-route limiter (used as a decorator in routers)
limiter = Limiter(
    # key_func decides WHO is being limited. Here: the client IP.
    # Behind a proxy/load balancer, run uvicorn with --proxy-headers so the real IP
    # comes from X-Forwarded-For (otherwise every user looks like the proxy's IP).
    key_func=get_remote_address,
    # memory:// = counters live in this process (fine for local, reset on restart).
    # With several servers, use a shared store: redis://localhost:6379
    storage_uri=settings.rate_limit_storage,
    headers_enabled=True,  # adds X-RateLimit-Limit / -Remaining / -Reset + Retry-After headers
    enabled=settings.rate_limit_enabled,  # turn off in tests
)


async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """429 from a @limiter.limit route, in the same {"detail": ...} shape as our other errors."""
    response = JSONResponse(
        status_code=429,
        content={"detail": f"Too many requests: limit is {exc.detail}. Try again later."},
    )
    # add Retry-After + X-RateLimit-* headers so clients know when to retry
    return request.app.state.limiter._inject_headers(response, request.state.view_rate_limit)


def setup_rate_limit(app: FastAPI) -> None:
    app.state.limiter = limiter  # slowapi's decorator looks for it here
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
    if settings.rate_limit_enabled:
        app.add_middleware(
            GlobalRateLimitMiddleware,
            limit=settings.rate_limit_default,
            storage_uri=settings.rate_limit_storage,
            exempt_paths=("/health",),  # health checks (load balancer, Docker) must never get 429
        )
