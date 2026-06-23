"""add engagement_count to content_item

Revision ID: 0008
Revises: 0007
Create Date: 2026-06-23

"""
import sqlalchemy as sa

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "content_item",
        sa.Column("engagement_count", sa.Integer(), nullable=False, server_default="0"),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_column("content_item", "engagement_count", schema="sip")
