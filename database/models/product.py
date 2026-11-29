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
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class Product(Base):
    __tablename__ = "products"

    __table_args__ = (
        CheckConstraint(
            "calories_per_100g >= 0",
            name="check_product_calories_nonnegative",
        ),
        CheckConstraint(
            "protein_per_100g >= 0",
            name="check_product_protein_nonnegative",
        ),
        CheckConstraint(
            "fat_per_100g >= 0",
            name="check_product_fat_nonnegative",
        ),
        CheckConstraint(
            "carbs_per_100g >= 0",
            name="check_product_carbs_nonnegative",
        ),
        CheckConstraint(
            "default_portion_g IS NULL OR default_portion_g > 0",
            name="check_product_portion_positive",
        ),
        Index("ix_products_name", "name"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Название продукта
    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    # Альтернативные названия
    aliases: Mapped[list[str]] = mapped_column(
        ARRAY(String(200)),
        nullable=False,
        default=list,
    )

    # Пищевая ценность на 100 граммов
    calories_per_100g: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
    )

    protein_per_100g: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
    )

    fat_per_100g: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
    )

    carbs_per_100g: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
    )

    # Стандартная порция
    default_portion_g: Mapped[Decimal | None] = mapped_column(
        Numeric(8, 2),
        nullable=True,
    )

    # Кто добавил продукт
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )