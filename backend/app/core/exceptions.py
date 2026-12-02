from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

# Custom app errors: raise them anywhere (routers, services) and the handlers below
# turn them into HTTP responses. Like custom Error classes + an Express error middleware.
# Services raise these instead of HTTPException, so the business logic doesn't know about HTTP.


class NotFoundError(Exception):
    def __init__(self, resource: str, resource_id: int | str):
        self.resource = resource
        self.resource_id = resource_id


class ConflictError(Exception):
    """The request clashes with the current state (duplicate email, product still in orders...)."""

    def __init__(self, message: str):
        self.message = message


async def not_found_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"detail": f"{exc.resource} with id={exc.resource_id} not found"},
    )


async def conflict_handler(request: Request, exc: ConflictError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": exc.message})


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(NotFoundError, not_found_handler)
    app.add_exception_handler(ConflictError, conflict_handler)
