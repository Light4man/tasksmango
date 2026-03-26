"""Add count tracking fields for habits."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0002_add_count_tracking"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("activities", sa.Column("target_value", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("activities", "target_value")
