from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class Training(Base):
    __tablename__ = "trainings"

    __table_args__ = (
        CheckConstraint("duration_minutes > 0", name="check_training_duration_positive"),
        Index("ix_trainings_user_date", "user_id", "trained_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    trained_date: Mapped[date] = mapped_column(Date, nullable=False)
    training_type: Mapped[str] = mapped_column(String(30), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class TrainingExercise(Base):
    __tablename__ = "training_exercises"

    __table_args__ = (
        CheckConstraint("sets_count > 0", name="check_exercise_sets_positive"),
        CheckConstraint("reps_count > 0", name="check_exercise_reps_positive"),
        CheckConstraint("weight_kg IS NULL OR weight_kg >= 0", name="check_exercise_weight_nonnegative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    training_id: Mapped[int] = mapped_column(
        ForeignKey("trainings.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    sets_count: Mapped[int] = mapped_column(Integer, nullable=False)
    reps_count: Mapped[int] = mapped_column(Integer, nullable=False)
    weight_kg: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
