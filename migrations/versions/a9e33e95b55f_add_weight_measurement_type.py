
"""add weight measurement type

Revision ID: a9e33e95b55f
Revises: cfc4f93b2cdf
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a9e33e95b55f"
down_revision: Union[str, Sequence[str], None] = "cfc4f93b2cdf"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "weight_logs",
        sa.Column(
            "measurement_type",
            sa.String(length=10),
            nullable=True,
        ),
    )

    op.execute(
        "UPDATE weight_logs "
        "SET measurement_type = 'morning' "
        "WHERE measurement_type IS NULL"
    )

    op.alter_column(
        "weight_logs",
        "measurement_type",
        existing_type=sa.String(length=10),
        nullable=False,
    )

    op.create_unique_constraint(
        "uq_weight_logs_user_date_type",
        "weight_logs",
        ["user_id", "logged_date", "measurement_type"],
    )

    op.create_check_constraint(
        "check_weight_measurement_type",
        "weight_logs",
        "measurement_type IN ('morning', 'afternoon', 'evening')",
    )


def downgrade() -> None:
    op.drop_constraint(
        "check_weight_measurement_type",
        "weight_logs",
        type_="check",
    )

    op.drop_constraint(
        "uq_weight_logs_user_date_type",
        "weight_logs",
        type_="unique",
    )

    op.drop_column(
        "weight_logs",
        "measurement_type",
    )
