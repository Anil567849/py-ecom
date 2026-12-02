from pydantic import BaseModel


class Token(BaseModel):
    """OAuth2 standard login response. Swagger's "Authorize" button expects these exact names."""

    access_token: str
    token_type: str = "bearer"
