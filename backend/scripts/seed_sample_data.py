from __future__ import annotations

import asyncio
from datetime import date
from decimal import Decimal
from pathlib import Path
import sys

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.append(str(BACKEND_DIR))

from app.core.config import get_database_url  # noqa: E402
from app.models import FinancialStatement, Index, IndexConstituent, PriceHistory, Ticker  # noqa: E402
from app.models.enums import PeriodType  # noqa: E402
from app.services.company_fundamentals import refresh_company_snapshots  # noqa: E402


async def seed() -> None:
    engine = create_async_engine(get_database_url(), future=True)
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)

    async with sessionmaker() as session:
        existing = (await session.execute(select(Ticker).limit(1))).scalar_one_or_none()
        if existing:
            print("Seed skipped: tickers already exist.")
            return

        tickers = [
            Ticker(symbol="AAPL", company_name="Apple Inc.", sector="Technology", industry="Consumer Electronics"),
            Ticker(symbol="MSFT", company_name="Microsoft Corp.", sector="Technology", industry="Software"),
            Ticker(symbol="GOOGL", company_name="Alphabet Inc.", sector="Communication Services", industry="Internet Content"),
        ]
        session.add_all(tickers)
        await session.flush()

        sample_index = Index(name="Sample Index", ticker_symbol="^SAMPLE", description="Sample index for testing")
        session.add(sample_index)
        await session.flush()

        constituents = [
            IndexConstituent(index_id=sample_index.id, ticker_id=tickers[0].id, date_added=date(2020, 1, 1)),
            IndexConstituent(index_id=sample_index.id, ticker_id=tickers[1].id, date_added=date(2020, 1, 1)),
            IndexConstituent(index_id=sample_index.id, ticker_id=tickers[2].id, date_added=date(2020, 1, 1)),
        ]
        session.add_all(constituents)

        statements = [
            FinancialStatement(
                ticker_id=tickers[0].id,
                report_date=date(2024, 6, 30),
                period_type=PeriodType.QUARTERLY,
                revenue=Decimal("90000000000"),
                net_income=Decimal("22000000000"),
                ebitda=Decimal("31000000000"),
                total_assets=Decimal("350000000000"),
                total_equity=Decimal("70000000000"),
                total_liabilities=Decimal("280000000000"),
                operating_cash_flow=Decimal("28000000000"),
                capex=Decimal("2500000000"),
                shares_outstanding=Decimal("15500000000"),
            ),
            FinancialStatement(
                ticker_id=tickers[1].id,
                report_date=date(2024, 6, 30),
                period_type=PeriodType.QUARTERLY,
                revenue=Decimal("62000000000"),
                net_income=Decimal("21000000000"),
                ebitda=Decimal("30000000000"),
                total_assets=Decimal("500000000000"),
                total_equity=Decimal("200000000000"),
                total_liabilities=Decimal("300000000000"),
                operating_cash_flow=Decimal("25000000000"),
                capex=Decimal("7000000000"),
                shares_outstanding=Decimal("7500000000"),
            ),
            FinancialStatement(
                ticker_id=tickers[2].id,
                report_date=date(2024, 6, 30),
                period_type=PeriodType.QUARTERLY,
                revenue=Decimal("80000000000"),
                net_income=Decimal("23000000000"),
                ebitda=Decimal("34000000000"),
                total_assets=Decimal("420000000000"),
                total_equity=Decimal("270000000000"),
                total_liabilities=Decimal("150000000000"),
                operating_cash_flow=Decimal("30000000000"),
                capex=Decimal("9000000000"),
                shares_outstanding=Decimal("6000000000"),
            ),
            FinancialStatement(
                ticker_id=tickers[0].id,
                report_date=date(2024, 3, 31),
                period_type=PeriodType.QUARTERLY,
                revenue=Decimal("88000000000"),
                net_income=Decimal("21000000000"),
                ebitda=Decimal("30000000000"),
                total_assets=Decimal("345000000000"),
                total_equity=Decimal("68000000000"),
                total_liabilities=Decimal("277000000000"),
                operating_cash_flow=Decimal("26000000000"),
                capex=Decimal("2400000000"),
                shares_outstanding=Decimal("15600000000"),
            ),
            FinancialStatement(
                ticker_id=tickers[1].id,
                report_date=date(2024, 3, 31),
                period_type=PeriodType.QUARTERLY,
                revenue=Decimal("60000000000"),
                net_income=Decimal("20000000000"),
                ebitda=Decimal("29000000000"),
                total_assets=Decimal("490000000000"),
                total_equity=Decimal("198000000000"),
                total_liabilities=Decimal("292000000000"),
                operating_cash_flow=Decimal("24000000000"),
                capex=Decimal("6500000000"),
                shares_outstanding=Decimal("7550000000"),
            ),
            FinancialStatement(
                ticker_id=tickers[2].id,
                report_date=date(2024, 3, 31),
                period_type=PeriodType.QUARTERLY,
                revenue=Decimal("77000000000"),
                net_income=Decimal("22000000000"),
                ebitda=Decimal("33000000000"),
                total_assets=Decimal("415000000000"),
                total_equity=Decimal("265000000000"),
                total_liabilities=Decimal("150000000000"),
                operating_cash_flow=Decimal("29000000000"),
                capex=Decimal("8500000000"),
                shares_outstanding=Decimal("6050000000"),
            ),
        ]
        session.add_all(statements)

        prices = [
            PriceHistory(ticker_id=tickers[0].id, date=date(2024, 6, 28), close=Decimal("210"), adjusted_close=Decimal("210")),
            PriceHistory(ticker_id=tickers[1].id, date=date(2024, 6, 28), close=Decimal("440"), adjusted_close=Decimal("440")),
            PriceHistory(ticker_id=tickers[2].id, date=date(2024, 6, 28), close=Decimal("180"), adjusted_close=Decimal("180")),
            PriceHistory(ticker_id=tickers[0].id, date=date(2024, 3, 29), close=Decimal("190"), adjusted_close=Decimal("190")),
            PriceHistory(ticker_id=tickers[1].id, date=date(2024, 3, 29), close=Decimal("420"), adjusted_close=Decimal("420")),
            PriceHistory(ticker_id=tickers[2].id, date=date(2024, 3, 29), close=Decimal("170"), adjusted_close=Decimal("170")),
        ]
        session.add_all(prices)

        await session.commit()
        await refresh_company_snapshots(session, [ticker.symbol for ticker in tickers], date(2024, 6, 30))
        print(f"Seed completed. sample_index_id={sample_index.id}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
