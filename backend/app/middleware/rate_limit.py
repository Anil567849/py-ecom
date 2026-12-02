"""Global per-IP rate limit for every request (like `app.use(rateLimit({ max: 100, windowMs: 60_000 }))`).

Why our own middleware instead of slowapi's SlowAPIMiddleware?
slowapi's middleware looks routes up in `app.routes`; recent FastAPI versions keep included
routers as nested `_IncludedRouter` objects, so it finds no handler and silently skips every
/api route. This version never looks at routes: it just counts requests per IP.

It uses `limits`, the same library slowapi uses internally:
  storage  = where counters live (memory, or Redis when running several servers)
  strategy = how they're counted (moving window = the last 60s, not "this clock minute")
"""

import math
import time

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from limits import parse
from limits.aio.strategies import MovingWindowRateLimiter
from limits.storage import storage_from_string
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.types import ASGIApp


class GlobalRateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app: ASGIApp,
        limit: str,
        storage_uri: str = "memory://",
        exempt_paths: tuple[str, ...] = (),
    ):
        super().__init__(app)
        self.limit = parse(limit)  # "100/minute" -> RateLimitItem(100 per 60s)
        # "async+" = the asyncio version of the storage (no blocking the event loop)
        self.strategy = MovingWindowRateLimiter(storage_from_string(f"async+{storage_uri}"))
        self.exempt_paths = exempt_paths

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.url.path in self.exempt_paths:
            return await call_next(request)

        key = get_remote_address(request)  # client IP
        allowed = await self.strategy.hit(self.limit, "global", key)  # count this request
        reset_time, remaining = await self.strategy.get_window_stats(self.limit, "global", key)

        headers = {
            "X-RateLimit-Limit": str(self.limit.amount),
            "X-RateLimit-Remaining": str(remaining),
            "X-RateLimit-Reset": str(math.ceil(reset_time)),  # unix timestamp
        }
        if not allowed:
            retry_after = max(1, math.ceil(reset_time - time.time()))
            return JSONResponse(
                status_code=429,
                content={"detail": f"Too many requests: limit is {self.limit}. Try again later."},
                headers={**headers, "Retry-After": str(retry_after)},
            )

        response = await call_next(request)
        response.headers.update(headers)
        return response
