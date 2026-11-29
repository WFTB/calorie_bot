from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class DailySummary(Base):
    __tablename__ = "daily_summaries"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "local_date",
            name="uq_daily_summaries_user_date",
        ),
        CheckConstraint(
            "calories_consumed >= 0",
            name="check_daily_calories_nonnegative",
        ),
        CheckConstraint(
            "protein_consumed_g >= 0",
            name="check_daily_protein_nonnegative",
        ),
        CheckConstraint(
            "fat_consumed_g >= 0",
            name="check_daily_fat_nonnegative",
        ),
        CheckConstraint(
            "carbs_consumed_g >= 0",
            name="check_daily_carbs_nonnegative",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Локальная дата пользователя
    local_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    # Фактически употреблённое количество
    calories_consumed: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=0,
    )

    protein_consumed_g: Mapped[Decimal] = mapped_column(
        Numeric(9, 2),
        nullable=False,
        default=0,
    )

    fat_consumed_g: Mapped[Decimal] = mapped_column(
        Numeric(9, 2),
        nullable=False,
        default=0,
    )

    carbs_consumed_g: Mapped[Decimal] = mapped_column(
        Numeric(9, 2),
        nullable=False,
        default=0,
    )

    # Нормы, действовавшие в этот день
    target_calories: Mapped[int | None] = mapped_column(
        nullable=True,
    )

    target_protein_g: Mapped[int | None] = mapped_column(
        nullable=True,
    )

    target_fat_g: Mapped[int | None] = mapped_column(
        nullable=True,
    )

    target_carbs_g: Mapped[int | None] = mapped_column(
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )