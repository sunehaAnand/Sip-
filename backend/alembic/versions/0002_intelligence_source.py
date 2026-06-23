"""create intelligence_source table

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-23

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

source_type_enum = sa.Enum(
    "x", "rss", "news_api", "youtube", "manual", name="source_type", schema="sip"
)


def upgrade() -> None:
    op.create_table(
        "intelligence_source",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("type", source_type_enum, nullable=False),
        sa.Column("url", sa.String(), nullable=True),
        sa.Column("language", sa.String(), nullable=False),
        sa.Column("region", sa.String(), nullable=False),
        sa.Column("reliability_grade", sa.String(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("intelligence_source", schema="sip")
    source_type_enum.drop(op.get_bind(), checkfirst=False)
