from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class WaterLog(Base):
    __tablename__ = "water_logs"

    __table_args__ = (
        CheckConstraint("amount_ml > 0", name="check_water_amount_positive"),
        Index("ix_water_logs_user_date", "user_id", "logged_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    logged_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount_ml: Mapped[Decimal] = mapped_column(
        Numeric(7, 0),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
