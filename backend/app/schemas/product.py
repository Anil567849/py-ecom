from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

# Pydantic models = request/response shapes (like Zod schemas / TS types that also validate).
# Common pattern: one model per use case instead of one "Product" for everything.
#
# Money: INPUT uses Decimal (exact; max 2 decimal places are enforced, so 9.999 is rejected).
#        OUTPUT uses float so the JSON is a plain number (Decimal would serialize as "499.00").

Price = Decimal  # alias just for readability
PRICE_FIELD = dict(gt=0, max_digits=10, decimal_places=2)


class ProductCreate(BaseModel):
    """Request body for POST (client never sends `id`)."""

    name: str = Field(min_length=2, max_length=100)
    description: str | None = None  # optional, defaults to None
    price: Price = Field(description="Price in INR", **PRICE_FIELD)
    stock: int = Field(default=0, ge=0)


class ProductUpdate(BaseModel):
    """Request body for PATCH. Every field optional, so the client sends only what changes."""

    name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = None
    price: Price | None = Field(default=None, **PRICE_FIELD)
    stock: int | None = Field(default=None, ge=0)


class ProductRead(BaseModel):
    """Response shape."""

    # from_attributes=True lets Pydantic read from an ORM object (product.name),
    # not only a dict (product["name"]). Needed when returning SQLAlchemy models.
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    price: float
    stock: int
    created_at: datetime
    updated_at: datetime


class ProductSort(StrEnum):
    NEWEST = "newest"
    PRICE_ASC = "price_asc"
    PRICE_DESC = "price_desc"
    NAME = "name"


class ProductFilter(BaseModel):
    """All list query params in one model: GET /products?q=shirt&min_price=100&sort=price_asc

    Used with Annotated[ProductFilter, Query()] so FastAPI reads the fields from the query string.
    """

    model_config = ConfigDict(extra="forbid")  # unknown query params give a 422 instead of being ignored

    q: str | None = Field(default=None, max_length=100, description="Search in name")
    min_price: Decimal | None = Field(default=None, ge=0)
    max_price: Decimal | None = Field(default=None, ge=0)
    in_stock: bool | None = None
    sort: ProductSort = ProductSort.NEWEST
    skip: int = Field(default=0, ge=0)
    limit: int = Field(default=10, ge=1, le=100)
