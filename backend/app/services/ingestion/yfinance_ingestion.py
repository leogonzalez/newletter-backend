"""YFinance ingestion for Layer 1 raw data."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Iterable

import pandas as pd
import yfinance as yf
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import FinancialStatement, PriceHistory, Ticker
from app.models.enums import PeriodType


def _to_decimal(value) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    if pd.isna(value):
        return None
    return Decimal(str(value))


def _coerce_date(value) -> date | None:
    if value is None:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime().date()
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def _get_info(ticker: yf.Ticker) -> dict:
    info = {}
    try:
        info = ticker.get_info()  # type: ignore[attr-defined]
    except Exception:
        try:
            info = ticker.info  # type: ignore[assignment]
        except Exception:
            info = {}
    return info or {}


def _get_statement_df(ticker: yf.Ticker, statement: str, period: PeriodType) -> pd.DataFrame | None:
    statement = statement.lower()
    period_key = "annual" if period == PeriodType.ANNUAL else "quarterly"

    getter = {
        ("income", PeriodType.ANNUAL): "financials",
        ("income", PeriodType.QUARTERLY): "quarterly_financials",
        ("balance", PeriodType.ANNUAL): "balance_sheet",
        ("balance", PeriodType.QUARTERLY): "quarterly_balance_sheet",
        ("cashflow", PeriodType.ANNUAL): "cashflow",
        ("cashflow", PeriodType.QUARTERLY): "quarterly_cashflow",
    }.get((statement, period))

    if getter:
        df = getattr(ticker, getter, None)
        if isinstance(df, pd.DataFrame) and not df.empty:
            return df

    # Fallback for newer API methods, if present.
    try:
        if statement == "income":
            df = ticker.get_income_stmt(freq=period_key)  # type: ignore[attr-defined]
        elif statement == "balance":
            df = ticker.get_balance_sheet(freq=period_key)  # type: ignore[attr-defined]
        else:
            df = ticker.get_cash_flow(freq=period_key)  # type: ignore[attr-defined]
        if isinstance(df, pd.DataFrame) and not df.empty:
            return df
    except Exception:
        return None

    return None


def _df_value(df: pd.DataFrame | None, labels: Iterable[str], period) -> Decimal | None:
    if df is None or df.empty:
        return None
    for label in labels:
        if label in df.index and period in df.columns:
            return _to_decimal(df.at[label, period])
    return None


def _collect_periods(dfs: Iterable[pd.DataFrame | None]) -> list:
    periods = []
    for df in dfs:
        if df is not None and not df.empty:
            periods.extend(list(df.columns))
    return list(dict.fromkeys(periods))


def _map_financials(
    income_df: pd.DataFrame | None,
    balance_df: pd.DataFrame | None,
    cashflow_df: pd.DataFrame | None,
    shares_outstanding: Decimal | None,
    period_type: PeriodType,
) -> list[dict]:
    field_map = {
        "revenue": (income_df, ["Total Revenue", "TotalRevenue"]),
        "net_income": (income_df, ["Net Income", "NetIncome", "Net Income Applicable To Common Shares"]),
        "ebitda": (income_df, ["EBITDA", "Ebitda"]),
        "total_assets": (balance_df, ["Total Assets", "TotalAssets"]),
        "total_equity": (
            balance_df,
            [
                "Total Stockholder Equity",
                "Total Equity Gross Minority Interest",
                "Total Equity",
            ],
        ),
        "total_liabilities": (balance_df, ["Total Liab", "Total Liabilities Net Minority Interest"]),
        "operating_cash_flow": (
            cashflow_df,
            ["Total Cash From Operating Activities", "Operating Cash Flow"],
        ),
        "capex": (cashflow_df, ["Capital Expenditures", "Capital Expenditure"]),
        "dividends_paid": (cashflow_df, ["Dividends Paid", "Cash Dividends Paid"]),
    }

    periods = _collect_periods([income_df, balance_df, cashflow_df])
    rows: list[dict] = []
    for period in periods:
        report_date = _coerce_date(period)
        if report_date is None:
            continue

        row = {
            "report_date": report_date,
            "period_type": period_type,
            "shares_outstanding": shares_outstanding,
        }
        for field, (df, labels) in field_map.items():
            row[field] = _df_value(df, labels, period)
        rows.append(row)

    return rows


async def _upsert_ticker(
    session: AsyncSession,
    symbol: str,
    info: dict,
) -> Ticker:
    symbol = symbol.upper()
    company_name = info.get("longName") or info.get("shortName") or symbol
    sector = info.get("sector")
    industry = info.get("industry")

    stmt = (
        insert(Ticker)
        .values(
            symbol=symbol,
            company_name=company_name,
            sector=sector,
            industry=industry,
            is_active=True,
        )
        .on_conflict_do_update(
            index_elements=["symbol"],
            set_={
                "company_name": company_name,
                "sector": sector,
                "industry": industry,
                "is_active": True,
            },
        )
    )
    await session.execute(stmt)
    result = await session.execute(select(Ticker).where(Ticker.symbol == symbol))
    return result.scalar_one()


async def _upsert_financials(
    session: AsyncSession,
    ticker_id: int,
    rows: list[dict],
) -> None:
    if not rows:
        return
    for row in rows:
        row["ticker_id"] = ticker_id
    insert_stmt = insert(FinancialStatement).values(rows)
    update_fields = {
        "revenue": insert_stmt.excluded.revenue,
        "net_income": insert_stmt.excluded.net_income,
        "total_assets": insert_stmt.excluded.total_assets,
        "total_equity": insert_stmt.excluded.total_equity,
        "total_liabilities": insert_stmt.excluded.total_liabilities,
        "operating_cash_flow": insert_stmt.excluded.operating_cash_flow,
        "capex": insert_stmt.excluded.capex,
        "dividends_paid": insert_stmt.excluded.dividends_paid,
        "shares_outstanding": insert_stmt.excluded.shares_outstanding,
    }
    stmt = insert_stmt.on_conflict_do_update(
        index_elements=["ticker_id", "report_date", "period_type"],
        set_=update_fields,
    )
    await session.execute(stmt)


async def _upsert_prices(
    session: AsyncSession,
    ticker_id: int,
    price_df: pd.DataFrame,
) -> None:
    if price_df.empty:
        return

    rows = []
    for idx, row in price_df.iterrows():
        report_date = _coerce_date(idx)
        if report_date is None:
            continue
        rows.append(
            {
                "ticker_id": ticker_id,
                "date": report_date,
                "open": _to_decimal(row.get("Open")),
                "high": _to_decimal(row.get("High")),
                "low": _to_decimal(row.get("Low")),
                "close": _to_decimal(row.get("Close")),
                "adjusted_close": _to_decimal(row.get("Adj Close"))
                if "Adj Close" in price_df.columns
                else _to_decimal(row.get("Close")),
                "volume": int(row.get("Volume")) if not pd.isna(row.get("Volume")) else None,
            }
        )

    if not rows:
        return

    insert_stmt = insert(PriceHistory).values(rows)
    update_fields = {
        "open": insert_stmt.excluded.open,
        "high": insert_stmt.excluded.high,
        "low": insert_stmt.excluded.low,
        "close": insert_stmt.excluded.close,
        "adjusted_close": insert_stmt.excluded.adjusted_close,
        "volume": insert_stmt.excluded.volume,
    }
    stmt = insert_stmt.on_conflict_do_update(
        index_elements=["ticker_id", "date"],
        set_=update_fields,
    )
    await session.execute(stmt)


async def ingest_ticker_data(
    session: AsyncSession,
    symbols: Iterable[str],
    start_date: date | None,
    end_date: date | None,
    periods: Iterable[PeriodType],
) -> None:
    for symbol in symbols:
        ticker = yf.Ticker(symbol)
        info = _get_info(ticker)
        ticker_row = await _upsert_ticker(session, symbol, info)

        shares_outstanding = info.get("sharesOutstanding")
        shares_decimal = _to_decimal(shares_outstanding)

        for period in periods:
            income_df = _get_statement_df(ticker, "income", period)
            balance_df = _get_statement_df(ticker, "balance", period)
            cashflow_df = _get_statement_df(ticker, "cashflow", period)

            rows = _map_financials(
                income_df,
                balance_df,
                cashflow_df,
                shares_decimal,
                period,
            )
            await _upsert_financials(session, ticker_row.id, rows)

        history_df = ticker.history(start=start_date, end=end_date, auto_adjust=False)
        if isinstance(history_df, pd.DataFrame):
            await _upsert_prices(session, ticker_row.id, history_df)

    await session.commit()
