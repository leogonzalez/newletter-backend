from __future__ import annotations

import argparse
import asyncio
from datetime import date, timedelta
from pathlib import Path
import sys

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.append(str(BACKEND_DIR))

from app.core.config import get_database_url  # noqa: E402
from app.models import Ticker  # noqa: E402
from app.models.enums import PeriodType  # noqa: E402
from app.services.company_fundamentals import refresh_company_snapshots  # noqa: E402
from app.services.ingestion.yfinance_ingestion import ingest_ticker_data  # noqa: E402

DEFAULT_LOOKBACK_DAYS = 730


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Refresh Layer 1 data + snapshots")
    parser.add_argument("--tickers", help="Comma-separated tickers (default: all in DB)")
    parser.add_argument("--start", help="Price history start date (YYYY-MM-DD)")
    parser.add_argument("--end", help="Price history end date (YYYY-MM-DD)")
    parser.add_argument(
        "--periods",
        default="annual,quarterly",
        help="Comma-separated statement periods: annual,quarterly",
    )
    return parser.parse_args()


def _parse_periods(value: str) -> list[PeriodType]:
    mapping = {
        "annual": PeriodType.ANNUAL,
        "quarterly": PeriodType.QUARTERLY,
    }
    tokens = [token.strip().lower() for token in value.split(",") if token.strip()]
    periods: list[PeriodType] = []
    for token in tokens:
        if token not in mapping:
            raise ValueError(f"Unsupported period: {token}")
        periods.append(mapping[token])
    return periods


async def run() -> None:
    args = parse_args()

    end_date = _parse_date(args.end) or date.today()
    start_date = _parse_date(args.start) or (end_date - timedelta(days=DEFAULT_LOOKBACK_DAYS))
    periods = _parse_periods(args.periods)

    engine = create_async_engine(get_database_url(), future=True)
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)

    async with sessionmaker() as session:
        if args.tickers:
            symbols = [symbol.strip().upper() for symbol in args.tickers.split(",") if symbol.strip()]
        else:
            result = await session.execute(select(Ticker.symbol))
            symbols = [row[0] for row in result.fetchall()]

        if not symbols:
            print("No tickers found. Add tickers before running updates.")
            return

        await ingest_ticker_data(session, symbols, start_date, end_date, periods)
        await refresh_company_snapshots(session, symbols, end_date)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(run())
