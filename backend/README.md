# SIP backend

FastAPI service for the Show Intelligence Platform. See `/CLAUDE.md` for the full module/foundation map.

## Local development

The database, broker, and identity provider **only** ever run via Docker Compose — never install Postgres, Redis, or Keycloak natively for this project.

```bash
cp .env.example .env          # fill in API keys as needed
docker compose up -d          # starts sip-db (5434), sip-redis (6379), sip-keycloak (8080), celery worker + beat
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

`sip-keycloak` auto-imports the `politikos` realm from `foundation/f1-sso/sip-realm-export.json` on start — the `sip-backend` OIDC client, all 12 SIP roles, and a few `test-*` users (password `Test1234!`) for local login testing via the password grant. `sip-celery-beat` schedules `generate_daily_intelligence_report` daily at 7am Asia/Kolkata; `sip-celery-worker` executes it. Run `docker compose down` when you're done; the named volume `sip-db-data` persists data across restarts (`docker compose down -v` to wipe it — Keycloak's dev-mode storage is in-memory and always resets).

## Tests

Tests run against the same dockerized Postgres (no mocking of the DB layer):

```bash
docker compose up -d
alembic upgrade head
pytest
```

## Lint and typecheck

```bash
ruff check .
mypy app
```

CI (`.github/workflows/backend-ci.yml`) runs lint, typecheck, test, and a Docker build on every push/PR touching `backend/`.
