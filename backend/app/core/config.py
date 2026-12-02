from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Reads values from environment variables / .env (like dotenv + Zod in one).

    Field names map to env vars case-insensitively: `database_url` <- DATABASE_URL.
    Types are validated: DEBUG=true becomes a real bool.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "py-ecom API"
    debug: bool = False
    database_url: str

    # Auth: no default for the secret, so the app refuses to start without it
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Frontends allowed to call the API from the browser.
    # In .env as JSON: CORS_ORIGINS=["http://localhost:3000","https://shop.example.com"]
    cors_origins: list[str] = ["http://localhost:3000"]


@lru_cache  # build Settings once and reuse it (a cached singleton)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
