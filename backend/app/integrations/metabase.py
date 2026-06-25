import time
from typing import Any

from jose import jwt


class MetabaseNotConfiguredError(Exception):
    pass


def generate_signed_embed_url(
    *,
    site_url: str,
    secret_key: str,
    dashboard_id: int,
    params: dict[str, Any],
    ttl_seconds: int,
    bordered: bool = True,
    titled: bool = True,
) -> str:
    """Metabase's static/signed embedding scheme: a short-lived HS256 JWT
    naming the dashboard and any *locked* params (Metabase enforces these
    server-side — a viewer can't override them from the iframe, which is
    what makes this row-level security rather than just a UI filter), then
    {site_url}/embed/dashboard/{token}.

    `params` here are exactly Metabase's locked params — e.g.
    {"show_brief_id": [str(show_brief_id)]} restricts the embedded
    dashboard to that one show's rows, enforced by Metabase itself based
    on how the dashboard's filters are configured (out of this code's
    control — that mapping lives in Metabase's admin UI).
    """
    if not secret_key:
        raise MetabaseNotConfiguredError("Metabase embedding secret key is not configured")

    payload = {
        "resource": {"dashboard": dashboard_id},
        "params": params,
        "exp": round(time.time()) + ttl_seconds,
    }
    token = jwt.encode(payload, secret_key, algorithm="HS256")

    query = f"#bordered={str(bordered).lower()}&titled={str(titled).lower()}"
    return f"{site_url}/embed/dashboard/{token}{query}"
