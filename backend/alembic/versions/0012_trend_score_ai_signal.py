"""add contextual_boost and is_breaking_news to trend_score

Revision ID: 0012
Revises: 0011
Create Date: 2026-06-23

"""
import sqlalchemy as sa

from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "trend_score", sa.Column("contextual_boost", sa.Integer(), nullable=True), schema="sip"
    )
    op.add_column(
        "trend_score", sa.Column("is_breaking_news", sa.Boolean(), nullable=True), schema="sip"
    )


def downgrade() -> None:
    op.drop_column("trend_score", "is_breaking_news", schema="sip")
    op.drop_column("trend_score", "contextual_boost", schema="sip")
