"""create content_tag table

Revision ID: 0005
Revises: 0004
Create Date: 2026-06-23

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, ENUM, UUID

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

# Reuses the "sentiment" enum type created by 0004 — must not recreate it.
# create_type=False only takes effect via the postgresql-dialect ENUM class;
# the generic sa.Enum(..., create_type=False) silently ignores the flag.
sentiment_enum = ENUM(
    "positive", "neutral", "negative", name="sentiment", schema="sip", create_type=False
)


def upgrade() -> None:
    op.create_table(
        "content_tag",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "item_id",
            UUID(as_uuid=True),
            sa.ForeignKey("sip.content_item.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("topic", sa.String(), nullable=False),
        sa.Column("category", sa.String(), nullable=False),
        sa.Column("keywords", ARRAY(sa.String()), nullable=False),
        sa.Column("sentiment", sentiment_enum, nullable=False),
        sa.Column("target_audience", sa.String(), nullable=False),
        sa.Column("complexity", sa.String(), nullable=False),
        sa.Column("evergreen_score", sa.Integer(), nullable=False),
        sa.Column("show_suitability_score", sa.Integer(), nullable=False),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("content_tag", schema="sip")
