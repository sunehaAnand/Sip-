"""create content_item table

Revision ID: 0003
Revises: 0002
Create Date: 2026-06-23

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

fact_check_status_enum = sa.Enum(
    "pending", "verified", "flagged", "rejected", name="fact_check_status", schema="sip"
)


def upgrade() -> None:
    op.create_table(
        "content_item",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "source_id",
            UUID(as_uuid=True),
            sa.ForeignKey("sip.intelligence_source.id"),
            nullable=False,
        ),
        sa.Column("external_id", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fact_check_status", fact_check_status_enum, nullable=False),
        sa.UniqueConstraint("source_id", "external_id", name="uq_content_item_source_external"),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("content_item", schema="sip")
    fact_check_status_enum.drop(op.get_bind(), checkfirst=False)
