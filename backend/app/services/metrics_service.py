"""Layer 3 metrics service built from Layer 1 raw data."""

from __future__ import annotations

from datetime import date
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import FinancialStatement, PriceHistory, Ticker
from app.services.valuation_engine import compute_company_metrics


def _price_from_history(history: PriceHistory | None) -> float | None:
    if history is None:
        return None
    if history.adjusted_close is not None:
        return float(history.adjusted_close)
    if history.close is not None:
        return float(history.close)
    return None


def _statement_payload(statement: FinancialStatement | None, price: float | None) -> dict[str, object]:
    if statement is None:
        return {"price": price}
    return {
        "price": price,
        "shares_outstanding": statement.shares_outstanding,
        "net_income": statement.net_income,
        "ebitda": statement.ebitda,
        "total_equity": statement.total_equity,
        "total_assets": statement.total_assets,
        "total_liabilities": statement.total_liabilities,
        "operating_cash_flow": statement.operating_cash_flow,
        "capex": statement.capex,
        "revenue": statement.revenue,
        "dividends_paid": statement.dividends_paid,
    }


async def _latest_financials(
    session: AsyncSession,
    tickers: Sequence[str],
    as_of_date: date,
) -> dict[str, FinancialStatement]:
    if not tickers:
        return {}
    stmt = (
        select(Ticker.symbol, FinancialStatement)
        .join(FinancialStatement, FinancialStatement.ticker_id == Ticker.id)
        .where(
            Ticker.symbol.in_(tickers),
            FinancialStatement.report_date <= as_of_date,
        )
        .order_by(Ticker.symbol, FinancialStatement.report_date.desc())
    )
    result = await session.execute(stmt)
    rows = result.all()
    latest: dict[str, FinancialStatement] = {}
    for symbol, statement in rows:
        if symbol not in latest:
            latest[symbol] = statement
    return latest


async def _latest_prices(
    session: AsyncSession,
    tickers: Sequence[str],
    as_of_date: date,
) -> dict[str, PriceHistory]:
    if not tickers:
        return {}
    stmt = (
        select(Ticker.symbol, PriceHistory)
        .join(PriceHistory, PriceHistory.ticker_id == Ticker.id)
        .where(
            Ticker.symbol.in_(tickers),
            PriceHistory.date <= as_of_date,
        )
        .order_by(Ticker.symbol, PriceHistory.date.desc())
    )
    result = await session.execute(stmt)
    rows = result.all()
    latest: dict[str, PriceHistory] = {}
    for symbol, price in rows:
        if symbol not in latest:
            latest[symbol] = price
    return latest


async def build_layer3_metrics(
    session: AsyncSession,
    tickers: Sequence[str],
    as_of_date: date,
) -> dict[str, dict[str, float]]:
    """Return Layer 3 metrics keyed by ticker symbol."""
    if not tickers:
        return {}

    financials = await _latest_financials(session, tickers, as_of_date)
    prices = await _latest_prices(session, tickers, as_of_date)

    metrics: dict[str, dict[str, float]] = {}
    for ticker in tickers:
        statement = financials.get(ticker)
        price_history = prices.get(ticker)
        price = _price_from_history(price_history)
        payload = _statement_payload(statement, price)
        metrics[ticker] = compute_company_metrics(payload)

    return metrics
