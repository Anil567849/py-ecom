from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.base import TimestampMixin, str_enum

if TYPE_CHECKING:  # import only for type hints, which avoids circular imports at runtime
    from app.models.order import Order


class UserRole(StrEnum):
    CUSTOMER = "customer"
    ADMIN = "admin"


class User(TimestampMixin, Base):
    __tablename__ = "users"

    # Mapped[type] = the Python type; mapped_column(...) = the DB column details.
    # Mapped[str] means NOT NULL; Mapped[str | None] means nullable.
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str | None] = mapped_column(String(100))
    role: Mapped[UserRole] = mapped_column(str_enum(UserRole), default=UserRole.CUSTOMER)
    is_active: Mapped[bool] = mapped_column(default=True)

    # One-to-many: user.orders -> list[Order]. Not a column; SQLAlchemy joins via orders.user_id.
    # back_populates keeps both sides in sync (order.user <-> user.orders).
    orders: Mapped[list["Order"]] = relationship(back_populates="user")

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email} role={self.role}>"
