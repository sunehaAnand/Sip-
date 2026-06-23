"""create show_format table

Revision ID: 0013
Revises: 0012
Create Date: 2026-06-23

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "show_format",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("purpose", sa.Text(), nullable=False),
        sa.Column("format_type", sa.String(), nullable=False),
        sa.Column("ideal_duration_min", sa.Integer(), nullable=False),
        sa.Column("ideal_duration_max", sa.Integer(), nullable=False),
        sa.Column("guest_count_min", sa.Integer(), nullable=False),
        sa.Column("guest_count_max", sa.Integer(), nullable=False),
        sa.Column("best_for", sa.Text(), nullable=False),
        sa.Column("segments", sa.JSON(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column(
            "supersedes_id", UUID(as_uuid=True), sa.ForeignKey("sip.show_format.id"), nullable=True
        ),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("show_format", schema="sip")
