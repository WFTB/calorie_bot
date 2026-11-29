"""add sleep and steps tracking

Revision ID: e6a7c9d2f1b4
Revises: d4f1a8b2c3e5
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e6a7c9d2f1b4"
down_revision: Union[str, Sequence[str], None] = "d4f1a8b2c3e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "sleep_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("logged_date", sa.Date(), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("quality", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "logged_date", name="uq_sleep_user_date"),
        sa.CheckConstraint("duration_minutes IS NULL OR duration_minutes >= 0", name="check_sleep_duration_nonnegative"),
        sa.CheckConstraint("quality IS NULL OR quality BETWEEN 1 AND 5", name="check_sleep_quality_range"),
    )
    op.create_table(
        "step_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("logged_date", sa.Date(), nullable=False),
        sa.Column("steps", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "logged_date", name="uq_steps_user_date"),
        sa.CheckConstraint("steps >= 0", name="check_steps_nonnegative"),
    )


def downgrade() -> None:
    op.drop_table("step_logs")
    op.drop_table("sleep_logs")
