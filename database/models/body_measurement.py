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


class BodyMeasurement(Base):
    __tablename__ = "body_measurements"

    __table_args__ = (
        CheckConstraint("shoulders_cm IS NULL OR shoulders_cm > 0", name="check_body_shoulders_positive"),
        CheckConstraint("chest_cm IS NULL OR chest_cm > 0", name="check_body_chest_positive"),
        CheckConstraint("abdomen_cm IS NULL OR abdomen_cm > 0", name="check_body_abdomen_positive"),
        CheckConstraint("waist_cm IS NULL OR waist_cm > 0", name="check_body_waist_positive"),
        CheckConstraint("hips_cm IS NULL OR hips_cm > 0", name="check_body_hips_positive"),
        CheckConstraint("neck_cm IS NULL OR neck_cm > 0", name="check_body_neck_positive"),
        CheckConstraint("arms_cm IS NULL OR arms_cm > 0", name="check_body_arms_positive"),
        CheckConstraint("legs_cm IS NULL OR legs_cm > 0", name="check_body_legs_positive"),
        Index("ix_body_measurements_user_date", "user_id", "measured_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    measured_date: Mapped[date] = mapped_column(Date, nullable=False)
    shoulders_cm: Mapped[Decimal | None] = mapped_column(Numeric(5, 1), nullable=True)
    chest_cm: Mapped[Decimal | None] = mapped_column(Numeric(5, 1), nullable=True)
    abdomen_cm: Mapped[Decimal | None] = mapped_column(Numeric(5, 1), nullable=True)
    waist_cm: Mapped[Decimal | None] = mapped_column(Numeric(5, 1), nullable=True)
    hips_cm: Mapped[Decimal | None] = mapped_column(Numeric(5, 1), nullable=True)
    neck_cm: Mapped[Decimal | None] = mapped_column(Numeric(5, 1), nullable=True)
    arms_cm: Mapped[Decimal | None] = mapped_column(Numeric(5, 1), nullable=True)
    legs_cm: Mapped[Decimal | None] = mapped_column(Numeric(5, 1), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
