from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.order import OrderStatus


# ---------- Request ----------
class OrderItemCreate(BaseModel):
    product_id: int = Field(ge=1)
    quantity: int = Field(ge=1, le=100)


class OrderCreate(BaseModel):
    """Client sends only product ids + quantities. Prices/total are computed on the server
    (never trust prices from the client)."""

    items: list[OrderItemCreate] = Field(min_length=1, max_length=50)  # nested models are validated too


class OrderStatusUpdate(BaseModel):
    """Admin moves an order forward. Cancelling has its own endpoint (it must restore stock)."""

    status: Literal[OrderStatus.PAID, OrderStatus.SHIPPED]


class OrderFilter(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: OrderStatus | None = None
    skip: int = Field(default=0, ge=0)
    limit: int = Field(default=10, ge=1, le=100)


# ---------- Response ----------
class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_name: str  # from the OrderItem.product_name property (needs item.product loaded)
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
