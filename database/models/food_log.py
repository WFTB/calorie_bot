from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class FoodLog(Base):
    __tablename__ = "food_logs"

    __table_args__ = (
        CheckConstraint(
            "grams > 0",
            name="check_food_log_grams_positive",
        ),
        CheckConstraint(
            "calories >= 0",
            name="check_food_log_calories_nonnegative",
        ),
        CheckConstraint(
            "protein_g >= 0",
            name="check_food_log_protein_nonnegative",
        ),
        CheckConstraint(
            "fat_g >= 0",
            name="check_food_log_fat_nonnegative",
        ),
        CheckConstraint(
            "carbs_g >= 0",
            name="check_food_log_carbs_nonnegative",
        ),
        Index(
            "ix_food_logs_user_logged_at",
            "user_id",
            "logged_at",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    product_id: Mapped[int | None] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Дата и время приёма пищи
    logged_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    # Тип приёма пищи: breakfast, lunch, dinner, snack
    meal_slot: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    # Исходное сообщение пользователя
    raw_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Количество продукта
    grams: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
    )

    # Зафиксированные значения КБЖУ
    calories: Mapped[Decimal] = mapped_column(
        Numeric(9, 2),
        nullable=False,
    )

    protein_g: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
    )

    fat_g: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
    )

    carbs_g: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )