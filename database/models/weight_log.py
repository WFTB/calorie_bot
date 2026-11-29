from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class WeightLog(Base):
    __tablename__ = "weight_logs"

    ____table_args__ = (
        UniqueConstraint(
            "user_id",
            "logged_date",
            name="uq_weight_logs_user_date",
        ),
        CheckConstraint(
            "raw_weight_kg > 0",
            name="check_weight_positive",
        ),
)

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    logged_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    raw_weight_kg: Mapped[Decimal] = mapped_column(
        Numeric(6, 2),
        nullable=False,
    )

    ema_weight_kg: Mapped[Decimal | None] = mapped_column(
        Numeric(6, 2),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )