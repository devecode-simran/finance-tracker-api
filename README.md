# Finance Tracker API

FastAPI backend for the [Finance Tracker](https://github.com/devecode-simran/finance-tracker-web) app — JWT auth, transactions, budgets, goals, analytics, and export.

**Frontend repo:** [finance-tracker-web](https://github.com/devecode-simran/finance-tracker-web)

## Tech Stack

FastAPI · SQLAlchemy 2.0 · PostgreSQL · Alembic · JWT · Pydantic v2 · Docker

## Local Development

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
copy .env.example .env          # then fill in values
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- API docs: http://localhost:8000/api/v1/docs
- Health check: http://localhost:8000/health

## Seed Demo Data

```bash
# Windows
$env:PYTHONPATH="."
python scripts/seed.py --force
```

Creates sample categories, transactions, budgets, goals, and notifications for the default demo user (see `scripts/seed.py` for credentials).

## Environment Variables

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL connection string (`postgresql+psycopg://...`) |
| `JWT_SECRET_KEY` | Secret for signing JWTs (use a long random value in production) |
| `ENVIRONMENT` | `development` or `production` |
| `CORS_ALLOWED_ORIGINS` | JSON array of allowed frontend origins |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime (default `15`) |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime (default `7`) |

For Supabase, append `?sslmode=require` to the connection string.

## Docker

```bash
docker build -t finance-tracker-api .
docker run -p 8000:8000 --env-file .env finance-tracker-api
```

Migrations run automatically on container start via `entrypoint.sh`.

## Deploy (Render)

1. Connect this repo to Render as a **Web Service**
2. Use the included **Dockerfile**
3. Set environment variables (especially `DATABASE_URL`, `JWT_SECRET_KEY`, `CORS_ALLOWED_ORIGINS`)
4. Health check path: `/health`

## Tests

```bash
pytest --cov=app
```

Requires a running PostgreSQL instance (see `.env.example`).
