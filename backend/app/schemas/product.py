from pydantic import BaseModel, Field

# Pydantic models = request/response shapes (like Zod schemas / TS types that also validate).
# Common pattern: one model per use case instead of one "Product" for everything.


class ProductBase(BaseModel):
    """Fields shared by create + read."""

    name: str = Field(min_length=2, max_length=100)
    description: str | None = None  # optional, defaults to None
    price: float = Field(gt=0, description="Price in INR")
    stock: int = Field(default=0, ge=0)


class ProductCreate(ProductBase):
    """Request body for POST. Same as base (client never sends `id`)."""


class ProductUpdate(BaseModel):
    """Request body for PATCH. Every field optional, so the client sends only what changes."""

    name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = None
    price: float | None = Field(default=None, gt=0)
    stock: int | None = Field(default=None, ge=0)


class ProductRead(ProductBase):
    """Response shape. Adds server-generated fields."""

    id: int
