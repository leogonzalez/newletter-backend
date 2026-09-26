IndexLab - Financial Research Terminal (local-first)

Status
- Backend: FastAPI + SQLAlchemy async models + IndexLab rebalance analysis.
- Frontend: not scaffolded yet.

Prerequisites
- Docker + Docker Compose (for Postgres and API)
- Python 3.11+ (optional if you run API outside Docker)

Signups / API Keys
- None required for current setup.
- Optional later: financial data providers (FMP, Bloomberg, etc.).

Environment Variables
API / Backend
- `DATABASE_URL`: async SQLAlchemy URL.
  - Docker default: `postgresql+asyncpg://postgres:postgres@db:5432/indexlab`
  - Local default: `postgresql+asyncpg://postgres:postgres@localhost:5432/indexlab`

Postgres (docker-compose)
- `POSTGRES_DB` (default: `indexlab`)
- `POSTGRES_USER` (default: `postgres`)
- `POSTGRES_PASSWORD` (default: `postgres`)

Install / Setup (Docker-first)
1) Build and start the services:
   - `docker compose up --build`
2) API will be available at:
   - `http://localhost:8000`
3) Health check:
   - `curl http://localhost:8000/healthz`

Database Setup (Migrations + Seed Data)
1) Apply migrations:
   - `docker compose run --rm api python -m alembic upgrade head`
2) Seed sample data (tickers, index, statements, prices):
   - `docker compose run --rm api python scripts/seed_sample_data.py`
3) The seed script prints `sample_index_id` for use in the rebalance endpoint.

One-shot bootstrap (migrations + seed)
- `docker compose run --rm api python scripts/bootstrap_db.py`

Run the API locally (without Docker)
1) Create a venv and install dependencies:
   - `python3 -m venv .venv`
   - `. .venv/bin/activate`
   - `pip install -r backend/requirements.txt`
2) Export a local `DATABASE_URL` if needed.
3) Start the API:
   - `cd backend`
   - `uvicorn app.main:app --host 0.0.0.0 --port 8000`

Local DB Setup (without Docker)
1) Ensure Postgres is running locally and `DATABASE_URL` points at it.
2) Run migrations:
   - `python -m alembic -c backend/alembic.ini upgrade head`
3) Seed sample data:
   - `python backend/scripts/seed_sample_data.py`

One-shot bootstrap (local):
- `python backend/scripts/bootstrap_db.py`

Update Instructions
1) Pull latest changes:
   - `git pull`
2) Rebuild containers (if using Docker):
   - `docker compose up --build`
3) If running locally, re-install dependencies:
   - `pip install -r backend/requirements.txt`

IndexLab Rebalance Analysis Endpoint
POST `http://localhost:8000/index-lab/rebalance/analysis`

Example payload:
```
{
  "base_index_id": 1,
  "as_of_date": "2024-06-30",
  "previous_date": "2024-03-31",
  "weighting": {
    "method": "custom",
    "formula": "(fcf_yield * 0.5) + (roe * 0.5)"
  },
  "metrics": {
    "AAPL": {"fcf_yield": 0.04, "roe": 0.33},
    "MSFT": {"fcf_yield": 0.03, "roe": 0.29}
  }
}
```

Notes
- Layer 3 metrics are computed on the fly from raw Layer 1 data if the index universe is in the database.
- Custom universes require metrics to be supplied in the request unless you later add an ingestion pipeline.

YFinance Ingestion (Layer 1)
1) Run the ingestion script (Docker):
   - `docker compose run --rm api python scripts/ingest_yfinance.py --tickers AAPL,MSFT --start 2023-01-01`
2) Run the ingestion script (local):
   - `python backend/scripts/ingest_yfinance.py --tickers AAPL,MSFT --start 2023-01-01`

Notes:
- yfinance does not require API keys, but data coverage can be inconsistent.
- The ingestion script upserts data (safe to re-run).

Company Data Refresh (latest + LTM + 24 months prices)
1) Refresh all tickers in DB (Docker):
   - `docker compose run --rm api python scripts/update_company_data.py`
2) Refresh selected tickers (local):
   - `python backend/scripts/update_company_data.py --tickers AAPL,MSFT`

Notes:
- The refresh script pulls quarterly + annual statements, updates the last 24 months of prices, and refreshes latest/LTM snapshots.
