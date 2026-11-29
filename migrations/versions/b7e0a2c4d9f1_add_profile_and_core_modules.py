"""add profile fields and core tracking modules

Revision ID: b7e0a2c4d9f1
Revises: a9e33e95b55f
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "b7e0a2c4d9f1"
down_revision: Union[str, Sequence[str], None] = "a9e33e95b55f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("nutrition_mode", sa.String(length=30), nullable=True))
    op.add_column("users", sa.Column("water_target_ml", sa.Integer(), nullable=False, server_default="2000"))
    op.add_column("users", sa.Column("notifications_enabled", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("users", sa.Column("quiet_hours_start", sa.String(length=5), nullable=True))
    op.add_column("users", sa.Column("quiet_hours_end", sa.String(length=5), nullable=True))
    op.add_column(
        "users",
        sa.Column(
            "notification_settings",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
    )
    op.alter_column("users", "water_target_ml", server_default=None)
    op.alter_column("users", "notifications_enabled", server_default=None)
    op.alter_column("users", "notification_settings", server_default=None)

    op.create_table(
        "water_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("logged_date", sa.Date(), nullable=False),
        sa.Column("amount_ml", sa.Numeric(7, 0), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.CheckConstraint("amount_ml > 0", name="check_water_amount_positive"),
    )
    op.create_index("ix_water_logs_user_date", "water_logs", ["user_id", "logged_date"])

    op.create_table(
        "body_measurements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("measured_date", sa.Date(), nullable=False),
        sa.Column("shoulders_cm", sa.Numeric(5, 1), nullable=True),
        sa.Column("chest_cm", sa.Numeric(5, 1), nullable=True),
        sa.Column("abdomen_cm", sa.Numeric(5, 1), nullable=True),
        sa.Column("waist_cm", sa.Numeric(5, 1), nullable=True),
        sa.Column("hips_cm", sa.Numeric(5, 1), nullable=True),
        sa.Column("neck_cm", sa.Numeric(5, 1), nullable=True),
        sa.Column("arms_cm", sa.Numeric(5, 1), nullable=True),
        sa.Column("legs_cm", sa.Numeric(5, 1), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_body_measurements_user_date", "body_measurements", ["user_id", "measured_date"])

    op.create_table(
        "trainings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("trained_date", sa.Date(), nullable=False),
        sa.Column("training_type", sa.String(30), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.CheckConstraint("duration_minutes > 0", name="check_training_duration_positive"),
    )
    op.create_index("ix_trainings_user_date", "trainings", ["user_id", "trained_date"])

    op.create_table(
        "training_exercises",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("training_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("sets_count", sa.Integer(), nullable=False),
        sa.Column("reps_count", sa.Integer(), nullable=False),
        sa.Column("weight_kg", sa.Numeric(6, 2), nullable=True),
        sa.ForeignKeyConstraint(["training_id"], ["trainings.id"], ondelete="CASCADE"),
        sa.CheckConstraint("sets_count > 0", name="check_exercise_sets_positive"),
        sa.CheckConstraint("reps_count > 0", name="check_exercise_reps_positive"),
        sa.CheckConstraint("weight_kg IS NULL OR weight_kg >= 0", name="check_exercise_weight_nonnegative"),
    )

    op.create_table(
        "goals",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("goal_type", sa.String(30), nullable=False),
        sa.Column("target_value", sa.Numeric(10, 2), nullable=False),
        sa.Column("start_value", sa.Numeric(10, 2), nullable=True),
        sa.Column("deadline", sa.Date(), nullable=True),
        sa.Column("is_completed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )

    op.create_table(
        "achievements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(50), nullable=False),
        sa.Column("title", sa.String(100), nullable=False),
        sa.Column("awarded_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "code", name="uq_achievements_user_code"),
    )


def downgrade() -> None:
    op.drop_table("achievements")
    op.drop_table("goals")
    op.drop_table("training_exercises")
    op.drop_index("ix_trainings_user_date", table_name="trainings")
    op.drop_table("trainings")
    op.drop_index("ix_body_measurements_user_date", table_name="body_measurements")
    op.drop_table("body_measurements")
    op.drop_index("ix_water_logs_user_date", table_name="water_logs")
    op.drop_table("water_logs")
    op.drop_column("users", "notification_settings")
    op.drop_column("users", "quiet_hours_end")
    op.drop_column("users", "quiet_hours_start")
    op.drop_column("users", "notifications_enabled")
    op.drop_column("users", "water_target_ml")
    op.drop_column("users", "nutrition_mode")
