"""add bmi and recommended weekly change

Revision ID: c5d2f8e1a7b3
Revises: b7e0a2c4d9f1
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c5d2f8e1a7b3"
down_revision: Union[str, Sequence[str], None] = "b7e0a2c4d9f1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("bmi", sa.Numeric(4, 1), nullable=True))
    op.add_column(
        "users",
        sa.Column(
            "recommended_weekly_change_kg",
            sa.Numeric(4, 2),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "recommended_weekly_change_kg")
    op.drop_column("users", "bmi")
