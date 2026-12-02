"""Custom middleware: request ID + timing + access log + catch-all for unhandled errors.

Middleware wraps EVERY request (including 404s and /docs), before routing happens.
Same mental model as Express:

    app.use((req, res, next) => { const start = Date.now(); next(); ... })

Here `await call_next(request)` plays the role of `next()`: code before it runs on the
way in, code after it runs on the way out (with access to the response).
"""

import logging
import time
import uuid

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

logger = logging.getLogger("app.request")


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        # ---- before the route ----
        # Reuse the caller's ID (e.g. from a load balancer / the Next.js server) or make one.
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        # request.state = per-request storage (like res.locals / req.someField in Express).
        # Routes and exception handlers can read request.state.request_id.
        request.state.request_id = request_id
        start = time.perf_counter()

        try:
            response = await call_next(request)  # run the rest: other middleware, route, handlers
        except Exception:
            # Anything no exception handler caught. Log the full traceback on the server,
            # but never send internals to the client.
            duration_ms = (time.perf_counter() - start) * 1000
            logger.exception(
                "%s %s 500 %.1fms rid=%s", request.method, request.url.path, duration_ms, request_id
            )
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal server error", "request_id": request_id},
                headers={"X-Request-ID": request_id},
            )

        # ---- after the route ----
        duration_ms = (time.perf_counter() - start) * 1000
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = f"{duration_ms:.1f}ms"
        logger.info(
            "%s %s %s %.1fms rid=%s",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            request_id,
        )
        return response
