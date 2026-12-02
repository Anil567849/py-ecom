from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

# Pydantic models = request/response shapes (like Zod schemas / TS types that also validate).
# Common pattern: one model per use case instead of one "Product" for everything.
#
# price: DB stores Decimal (exact money); the API uses float so the JSON is a plain number
# (Pydantic would serialize Decimal as the string "499.00").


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

    # from_attributes=True lets Pydantic read from an ORM object (product.name),
    # not only a dict (product["name"]). Needed when returning SQLAlchemy models.
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime | None = None  # None while the router is still in-memory (until step 5)
