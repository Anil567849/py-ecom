from fastapi import FastAPI

from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.routers import products

# Like `const app = express()`.
# FastAPI builds OpenAPI docs automatically: /docs (Swagger) and /redoc.
app = FastAPI(title=settings.app_name, debug=settings.debug)

register_exception_handlers(app)

# Like `app.use("/api", productsRouter)`
app.include_router(products.router, prefix="/api")


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    # Return a dict and FastAPI serializes it to JSON (like res.json()).
    return {"status": "ok"}
