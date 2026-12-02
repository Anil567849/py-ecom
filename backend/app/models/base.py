from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column


class TimestampMixin:
    """Adds created_at / updated_at to any model that inherits it (like Mongoose `timestamps: true`)."""

    # server_default=func.now() -> Postgres fills it (DEFAULT now()), not Python
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


def str_enum(enum_cls: type[Enum], length: int = 20) -> SAEnum:
    """Store a Python enum as VARCHAR using its *values* ("admin"), not names ("ADMIN").

    native_enum=False avoids Postgres ENUM types, which are painful to change in migrations.
    """
    return SAEnum(
        enum_cls,
        native_enum=False,
        length=length,
        values_callable=lambda e: [m.value for m in e],
    )
