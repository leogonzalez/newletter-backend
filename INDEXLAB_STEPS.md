# IndexLab Implementation Steps

- [x] Scaffold backend core and async SQLAlchemy session.
- [x] Implement Layer 1 and Layer 2 SQLAlchemy models.
- [x] Implement IndexLab services (portfolio construction + rebalance analysis).
- [x] Add FastAPI entry point and IndexLab API route for rebalance analysis.
- [x] Add Layer 3 valuation engine + metrics fetch from raw data.
- [x] Add docker-compose stack for Postgres + API runtime config.
- [x] Run a quick smoke check with a sample payload.
- [x] Add Alembic migrations for Layer 1/2 schema.
- [x] Add sample seed data for a base index and tickers.
- [x] Add one-shot bootstrap script (migrations + seed).
- [x] Add yfinance ingestion to populate Layer 1 data.
- [x] Add company fundamentals snapshots (latest + LTM) and refresh script.

Notes:
- Keep Layer 3/4 calculations separate from raw storage.
- Update this file as progress is made.
