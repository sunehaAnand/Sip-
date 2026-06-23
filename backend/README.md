# SIP backend

FastAPI service for the Show Intelligence Platform. See `/CLAUDE.md` for the full module/foundation map.

## Local development

The database **only** ever runs via Docker Compose — never install Postgres natively for this project.

```bash
cp .env.example .env          # fill in API keys as needed
docker compose up -d          # starts sip-db on localhost:5434
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

Run `docker compose down` when you're done; the named volume `sip-db-data` persists data across restarts.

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
