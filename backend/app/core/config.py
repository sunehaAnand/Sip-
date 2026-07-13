from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class RoleContact(BaseModel):
    email: str | None = None
    whatsapp_phone: str | None = None


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="SIP_")

    app_name: str = "sip-backend"
    environment: str = "local"

    # CORS: the Next.js dev server runs on localhost:3000 and calls this API
    # directly from the browser with a Keycloak bearer token attached, so it
    # needs to be an allowed origin (credentials=True is required for the
    # Authorization header to be readable cross-origin).
    frontend_origins: list[str] = ["http://localhost:3000"]

    # Postgres always runs as the "sip-db" service in docker-compose.yml. Host
    # app connects via the port mapped to localhost; never point this at a
    # local Postgres install.
    database_url: str = "postgresql+asyncpg://sip:sip@localhost:5434/sip"
    db_schema: str = "sip"

    # F1 SSO (Keycloak OIDC). Keycloak only ever runs via the docker-compose
    # "sip-keycloak" service; host app connects via localhost like Postgres/Redis.
    keycloak_issuer: str = "http://localhost:8080/realms/politikos"
    keycloak_audience: str = "sip-backend"

    # F9 Observability
    otel_exporter_otlp_endpoint: str = "http://otel-collector:4317"

    # Celery broker/result backend. Like Postgres, Redis only ever runs via
    # the docker-compose "sip-redis" service.
    redis_url: str = "redis://localhost:6379/0"

    # External: X (Twitter) API v2
    x_api_base_url: str = "https://api.x.com/2"
    x_api_bearer_token: str = ""

    # External: NewsAPI
    news_api_base_url: str = "https://newsapi.org/v2"
    news_api_key: str = ""

    # F6 AI Service Layer (SIP-owned, backed by Anthropic Claude)
    anthropic_api_key: str = ""
    anthropic_base_url: str = "https://api.anthropic.com"
    ai_model: str = "claude-sonnet-4-6"
    ai_max_tokens: int = 1024

    # F2 Notifications (SIP-owned): email via AWS SES, WhatsApp via MSG91.
    # WhatsApp Business API requires templates pre-registered with Meta —
    # these are the registered template IDs for each approval event.
    aws_region: str = "ap-south-1"
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    ses_sender_email: str = "noreply@politikos.in"
    msg91_api_key: str = ""
    msg91_whatsapp_integrated_number: str = ""
    whatsapp_template_id_stage_submitted: str = ""
    whatsapp_template_id_stage_approved: str = ""
    whatsapp_template_id_stage_rejected: str = ""
    whatsapp_template_id_crew_assigned: str = ""
    whatsapp_template_id_guest_confirmation_requested: str = ""
    whatsapp_template_id_script_ready: str = ""
    whatsapp_template_id_broadcast_gate_submitted: str = ""
    whatsapp_template_id_broadcast_gate_cleared: str = ""
    whatsapp_template_id_broadcast_gate_rejected: str = ""
    whatsapp_template_id_broadcast_gate_escalated: str = ""
    # M10 broadcast gate escalation SLA (POL-SIP-049) — CLAUDE.md doesn't
    # specify a number; 48h matches the runbook-stated escalation language
    # ("escalation-after-48h") the ticket itself uses.
    broadcast_gate_escalation_hours: int = 48
    # role -> contact directory. No real user/contact directory exists yet
    # (Keycloak issues tokens but we don't query its admin API for role
    # membership or contact info) — this static config is the stand-in until
    # one does. e.g. {"content_lead": {"email": "...", "whatsapp_phone": "..."}}
    notification_recipients: dict[str, RoleContact] = {}

    # F3 File (SIP-owned): S3-compatible object storage. Always runs as the
    # docker-compose "sip-minio" service in dev — host app connects via the
    # port mapped to localhost, like Postgres/Redis/Keycloak. Real AWS S3 in
    # higher environments just means pointing the endpoint at AWS instead.
    f3_s3_endpoint_url: str = "http://localhost:9000"
    f3_s3_access_key: str = "sip-minio-admin"
    f3_s3_secret_key: str = "sip-minio-secret"
    f3_s3_bucket: str = "sip-files"
    f3_s3_region: str = "us-east-1"

    # M11 publish executor (POL-SIP-051). CLAUDE.md doesn't give per-platform
    # OAuth credentials or document each platform's real multi-step publish
    # protocol (YouTube resumable upload, Meta Graph API container creation,
    # X v2 media upload, etc.) — none of that can be meaningfully exercised
    # without live app credentials anyway. This models the one shape that
    # actually is real and testable: one HTTP POST per platform to a
    # configured base URL, with platform-specific payload shaping in
    # app/integrations/publish_clients.py. Empty by default; each platform's
    # base URL is configured per environment, same as x_api_base_url.
    publish_platform_base_urls: dict[str, str] = {}
    # Resolves PublishTarget.credential_vault_ref via AWS Secrets Manager —
    # see app/integrations/credential_vault.py. Reuses the same AWS
    # credentials as F2's SES client (aws_access_key_id/aws_secret_access_key
    # above); Secrets Manager and SES are both regional AWS services.
    publish_max_retries: int = 3
    publish_retry_backoff_seconds: int = 60
    # Shared secret for the inbound status webhook (POST .../webhook) —
    # platforms calling back asynchronously aren't SIP users, so they can't
    # carry a Keycloak bearer token; this is the simplest verifiable
    # alternative until a per-platform webhook-signing scheme is needed.
    publish_webhook_secret: str = ""

    # M13 analytics ingestion (POL-SIP-056). Same shape and same reasoning
    # as publish_platform_base_urls above — one HTTP GET per platform to a
    # configured base URL, normalized in app/integrations/analytics_clients.py.
    # Only 5 of PublishTarget's 11 platforms have analytics ingestion at all
    # (CLAUDE.md §7's explicit list — YouTube/X/Meta/LinkedIn/Spotify).
    analytics_platform_base_urls: dict[str, str] = {}
    # How long after publishing to keep polling a job for fresh metrics —
    # CLAUDE.md doesn't specify a cutoff; 30 days is a reasonable default
    # (most organic reach/engagement growth has leveled off by then) rather
    # than polling every published job forever.
    analytics_freshness_window_days: int = 30

    # F8 Reporting (POL-SIP-058): Metabase static/signed embedding — the
    # real, documented protocol (a short-lived HS256 JWT containing the
    # dashboard ID and any locked params, appended to
    # {site_url}/embed/dashboard/{token}). metabase_secret_key is the
    # "Embedding secret key" configured in Metabase's admin settings, not
    # something SIP generates.
    metabase_site_url: str = "http://localhost:3001"
    metabase_secret_key: str = ""
    # The M13 performance-analytics dashboard's ID within Metabase —
    # CLAUDE.md §5 names this as the one F8-embedded dashboard for SIP.
    metabase_dashboard_id: int = 1
    # Metabase's own docs recommend short-lived embed tokens; 10 minutes
    # is their suggested default.
    metabase_token_ttl_seconds: int = 600


settings = Settings()
