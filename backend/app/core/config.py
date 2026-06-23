from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="SIP_")

    app_name: str = "sip-backend"
    environment: str = "local"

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


settings = Settings()
