"""create publish_target table

Revision ID: 0030
Revises: 0029
Create Date: 2026-06-25

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0030"
down_revision = "0029"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "publish_target",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column(
            "platform",
            sa.Enum(
                "youtube",
                "instagram",
                "facebook",
                "x",
                "linkedin",
                "spotify",
                "whatsapp_channel",
                "telegram",
                "threads",
                "sharechat",
                "website",
                name="publish_platform",
                schema="sip",
            ),
            nullable=False,
        ),
        sa.Column("account_identifier", sa.String(), nullable=False),
        sa.Column("credential_vault_ref", sa.String(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.UniqueConstraint(
            "platform", "account_identifier", name="uq_publish_target_platform_account"
        ),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("publish_target", schema="sip")
