from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class WeightLog(Base):
    __tablename__ = "weight_logs"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "logged_date",
            "measurement_type",
            name="uq_weight_logs_user_date_type",
        ),
        CheckConstraint(
            "raw_weight_kg > 0",
            name="check_weight_positive",
        ),
        CheckConstraint(
            "measurement_type IN ('morning', 'afternoon', 'evening')",
            name="check_weight_measurement_type",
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

    measurement_type: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="morning",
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