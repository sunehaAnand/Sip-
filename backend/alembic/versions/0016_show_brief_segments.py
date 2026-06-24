"""add segments to show_brief

Revision ID: 0016
Revises: 0015
Create Date: 2026-06-24

"""
import sqlalchemy as sa

from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "show_brief", sa.Column("segments", sa.JSON(), nullable=True), schema="sip"
    )


def downgrade() -> None:
    op.drop_column("show_brief", "segments", schema="sip")
