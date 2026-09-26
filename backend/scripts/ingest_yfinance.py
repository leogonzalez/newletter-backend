from __future__ import annotations

import argparse
import asyncio
from datetime import date, timedelta
from pathlib import Path
import sys

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.append(str(BACKEND_DIR))

from app.core.config import get_database_url  # noqa: E402
from app.models.enums import PeriodType  # noqa: E402
from app.services.ingestion.yfinance_ingestion import ingest_ticker_data  # noqa: E402

DEFAULT_LOOKBACK_DAYS = 730


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value)


def _parse_periods(value: str) -> list[PeriodType]:
    tokens = [token.strip().lower() for token in value.split(",") if token.strip()]
    mapping = {
        "annual": PeriodType.ANNUAL,
        "quarterly": PeriodType.QUARTERLY,
    }
    periods: list[PeriodType] = []
    for token in tokens:
        if token not in mapping:
            raise ValueError(f"Unsupported period: {token}")
        periods.append(mapping[token])
    return periods


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingest Layer 1 data via yfinance")
    parser.add_argument("--tickers", required=True, help="Comma-separated tickers, e.g. AAPL,MSFT")
    parser.add_argument("--start", help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", help="End date (YYYY-MM-DD)")
    parser.add_argument(
        "--periods",
        default="annual,quarterly",
        help="Comma-separated periods: annual,quarterly",
    )
    return parser.parse_args()


async def run() -> None:
    args = parse_args()
    symbols = [symbol.strip().upper() for symbol in args.tickers.split(",") if symbol.strip()]
    if not symbols:
        raise ValueError("No tickers provided")

    end_date = _parse_date(args.end) or date.today()
    start_date = _parse_date(args.start) or (end_date - timedelta(days=DEFAULT_LOOKBACK_DAYS))
    periods = _parse_periods(args.periods)

    engine = create_async_engine(get_database_url(), future=True)
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)

    async with sessionmaker() as session:
    await ingest_ticker_data(session, symbols, start_date, end_date, periods)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(run())
