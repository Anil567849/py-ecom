# Import every model here so that:
# 1. Alembic sees all tables via Base.metadata (alembic/env.py does `import app.models`)
# 2. String relationships like relationship("Order") can be resolved
from app.models.order import Order, OrderItem, OrderStatus
from app.models.product import Product
from app.models.user import User, UserRole

__all__ = ["Order", "OrderItem", "OrderStatus", "Product", "User", "UserRole"]
