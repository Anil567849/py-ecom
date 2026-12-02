from fastapi import FastAPI

from app.core.config import settings

# Like `const app = express()`.
# FastAPI builds OpenAPI docs automatically: /docs (Swagger) and /redoc.
app = FastAPI(title=settings.app_name, debug=settings.debug)


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    # Return a dict and FastAPI serializes it to JSON (like res.json()).
    return {"status": "ok"}
