from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="SIP_")

    app_name: str = "sip-backend"
    environment: str = "local"

    # Postgres always runs as the "sip-db" service in docker-compose.yml.
    # Host app connects via the port mapped to localhost; never point this at a local Postgres install.
    database_url: str = "postgresql+asyncpg://sip:sip@localhost:5434/sip"
    db_schema: str = "sip"

    # F1 SSO (Keycloak OIDC)
    keycloak_issuer: str = "http://keycloak:8080/realms/politikos"
    keycloak_audience: str = "sip-backend"

    # F9 Observability
    otel_exporter_otlp_endpoint: str = "http://otel-collector:4317"


settings = Settings()
