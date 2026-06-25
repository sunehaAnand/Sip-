from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.core.config import settings
from app.integrations.metabase import generate_signed_embed_url


@dataclass
class EmbedToken:
    embed_url: str
    expires_at: datetime


def build_show_dashboard_embed_url(show_brief_id: UUID) -> EmbedToken:
    """Locks the M13 performance dashboard to one show's rows via
    Metabase's "show_brief_id" locked param — see
    app/integrations/metabase.py for what "locked" means and why that's
    the row-level security CLAUDE.md §5 calls for, not just a default
    filter value a viewer could change.
    """
    now = datetime.now(UTC)
    embed_url = generate_signed_embed_url(
        site_url=settings.metabase_site_url,
        secret_key=settings.metabase_secret_key,
        dashboard_id=settings.metabase_dashboard_id,
        params={"show_brief_id": [str(show_brief_id)]},
        ttl_seconds=settings.metabase_token_ttl_seconds,
    )
    return EmbedToken(
        embed_url=embed_url,
        expires_at=now + timedelta(seconds=settings.metabase_token_ttl_seconds),
    )
