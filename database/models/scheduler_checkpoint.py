from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class SchedulerCheckpoint(Base):
    __tablename__ = "scheduler_checkpoints"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "task_type",
            name="uq_scheduler_user_task",
        ),
        CheckConstraint(
            "task_type IN "
            "('reminder', 'weight_analysis', 'tdee_recalculation', "
            "'notify_water', 'notify_meal', 'notify_training', "
            "'notify_daily_summary', 'notify_weekly_summary')",
            name="check_scheduler_task_type",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    task_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    last_run_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    next_due_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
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