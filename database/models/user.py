from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Index,
    Numeric,
    String,
    Boolean,
    Integer,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class User(Base):
    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(
            "height_cm IS NULL OR height_cm > 0",
            name="check_user_height_positive",
        ),
        CheckConstraint(
            "current_weight_kg IS NULL OR current_weight_kg > 0",
            name="check_user_weight_positive",
        ),
        CheckConstraint(
            "age IS NULL OR age > 0",
            name="check_user_age_positive",
        ),
        Index("ix_users_telegram_id", "telegram_id", unique=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Telegram
    telegram_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )
    username: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )
    name: Mapped[str | None] = mapped_column(
    String(100),
    nullable=True,
    )

    # Основная информация
    timezone: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="Europe/Warsaw",
    )
    nutrition_mode: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )
    water_target_ml: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=2000,
    )
    notifications_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )
    quiet_hours_start: Mapped[str | None] = mapped_column(
        String(5),
        nullable=True,
    )
    quiet_hours_end: Mapped[str | None] = mapped_column(
        String(5),
        nullable=True,
    )
    notification_settings: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )

    sex: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True,
    )
        # Физическая активность
    activity_level: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    training_duration: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    daily_activity: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )
    
    age: Mapped[int | None] = mapped_column(nullable=True)

    height_cm: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True,
    )
    current_weight_kg: Mapped[Decimal | None] = mapped_column(
        Numeric(6, 2),
        nullable=True,
    )

    # Цели
    goal_type: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    target_weight_kg: Mapped[Decimal | None] = mapped_column(
        Numeric(6, 2),
        nullable=True,
    )

    # Рассчитанные нормы
    tdee: Mapped[int | None] = mapped_column(nullable=True)
    target_calories: Mapped[int | None] = mapped_column(nullable=True)
    target_protein_g: Mapped[int | None] = mapped_column(nullable=True)
    bmr: Mapped[int | None] = mapped_column(nullable=True)
    target_fat_g: Mapped[int | None] = mapped_column(nullable=True)
    target_carbs_g: Mapped[int | None] = mapped_column(nullable=True)
    bmi: Mapped[Decimal | None] = mapped_column(
        Numeric(4, 1),
        nullable=True,
    )
    recommended_weekly_change_kg: Mapped[Decimal | None] = mapped_column(
        Numeric(4, 2),
        nullable=True,
    )

    # Даты создания и обновления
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