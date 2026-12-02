from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.order import OrderStatus


# ---------- Request ----------
class OrderItemCreate(BaseModel):
    product_id: int = Field(ge=1)
    quantity: int = Field(ge=1, le=100)


class OrderCreate(BaseModel):
    """Client sends only product ids + quantities. Prices/total are computed on the server
    (never trust prices from the client)."""

    items: list[OrderItemCreate] = Field(min_length=1)  # nested models are validated too


# ---------- Response ----------
class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    quantity: int
    unit_price: float


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    status: OrderStatus
    total: float
    created_at: datetime
    items: list[OrderItemRead]  # filled from the order.items relationship
