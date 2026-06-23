"""GIN index for full-text search over content_item

Revision ID: 0006
Revises: 0005
Create Date: 2026-06-23

"""
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

_INDEX_NAME = "ix_content_item_search_tsv"


def upgrade() -> None:
    op.execute(
        f"""
        CREATE INDEX {_INDEX_NAME}
        ON sip.content_item
        USING gin (to_tsvector('english', coalesce(title, '') || ' ' || body))
        """
    )


def downgrade() -> None:
    op.execute(f"DROP INDEX {_INDEX_NAME}")
