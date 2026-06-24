"""add confidence to trend_score

Revision ID: 0014
Revises: 0013
Create Date: 2026-06-24

"""
import sqlalchemy as sa

from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "trend_score", sa.Column("confidence", sa.Integer(), nullable=True), schema="sip"
    )


def downgrade() -> None:
    op.drop_column("trend_score", "confidence", schema="sip")
