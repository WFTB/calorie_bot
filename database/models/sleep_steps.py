from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class SleepLog(Base):
    __tablename__ = "sleep_logs"

    __table_args__ = (
        UniqueConstraint("user_id", "logged_date", name="uq_sleep_user_date"),
        CheckConstraint(
            "duration_minutes IS NULL OR duration_minutes >= 0",
            name="check_sleep_duration_nonnegative",
        ),
        CheckConstraint(
            "quality IS NULL OR quality BETWEEN 1 AND 5",
            name="check_sleep_quality_range",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    logged_date: Mapped[date] = mapped_column(Date, nullable=False)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    quality: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class StepLog(Base):
    __tablename__ = "step_logs"

    __table_args__ = (
        UniqueConstraint("user_id", "logged_date", name="uq_steps_user_date"),
        CheckConstraint("steps >= 0", name="check_steps_nonnegative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    logged_date: Mapped[date] = mapped_column(Date, nullable=False)
    steps: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
