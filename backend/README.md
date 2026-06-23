# SIP backend

FastAPI service for the Show Intelligence Platform. See `/CLAUDE.md` for the full module/foundation map.

## Local development

The database and broker **only** ever run via Docker Compose — never install Postgres or Redis natively for this project.

```bash
cp .env.example .env          # fill in API keys as needed
docker compose up -d          # starts sip-db (5434), sip-redis (6379), celery worker + beat
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

`sip-celery-beat` schedules `generate_daily_intelligence_report` daily at 7am Asia/Kolkata; `sip-celery-worker` executes it. Run `docker compose down` when you're done; the named volume `sip-db-data` persists data across restarts (`docker compose down -v` to wipe it).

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
