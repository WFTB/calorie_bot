"""expand notification checkpoint task types

Revision ID: f2a4b8c9d7e1
Revises: e6a7c9d2f1b4
"""

from typing import Sequence, Union

from alembic import op


revision: str = "f2a4b8c9d7e1"
down_revision: Union[str, Sequence[str], None] = "e6a7c9d2f1b4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "check_scheduler_task_type",
        "scheduler_checkpoints",
        type_="check",
    )
    op.create_check_constraint(
        "check_scheduler_task_type",
        "scheduler_checkpoints",
        "task_type IN "
        "('reminder', 'weight_analysis', 'tdee_recalculation', "
        "'notify_water', 'notify_meal', 'notify_training', "
        "'notify_daily_summary', 'notify_weekly_summary')",
    )


def downgrade() -> None:
    op.drop_constraint(
        "check_scheduler_task_type",
        "scheduler_checkpoints",
        type_="check",
    )
    op.create_check_constraint(
        "check_scheduler_task_type",
        "scheduler_checkpoints",
        "task_type IN ('reminder', 'weight_analysis', 'tdee_recalculation')",
    )
