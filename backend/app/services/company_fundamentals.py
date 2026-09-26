"""Company fundamentals snapshots (latest + LTM)."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CompanyFundamentalsSnapshot, FinancialStatement, SnapshotType, Ticker
from app.models.enums import PeriodType


def _sum_quarters(statements: list[FinancialStatement], field: str) -> Decimal | None:
    if len(statements) < 4:
        return None
    values = []
    for statement in statements[:4]:
        value = getattr(statement, field)
        if value is None:
            return None
        values.append(value)
    return sum(values, Decimal("0"))


def _latest_statement(statements: list[FinancialStatement]) -> FinancialStatement | None:
    return statements[0] if statements else None


def _build_snapshot_row(
    ticker_id: int,
    snapshot_type: SnapshotType,
    as_of_date: date,
    period_end_date: date | None,
    revenue: Decimal | None,
    net_income: Decimal | None,
    ebitda: Decimal | None,
    operating_cash_flow: Decimal | None,
    capex: Decimal | None,
    dividends_paid: Decimal | None,
) -> dict[str, object]:
    return {
        "ticker_id": ticker_id,
        "snapshot_type": snapshot_type,
        "as_of_date": as_of_date,
        "period_end_date": period_end_date,
        "revenue": revenue,
        "net_income": net_income,
        "ebitda": ebitda,
        "operating_cash_flow": operating_cash_flow,
        "capex": capex,
        "dividends_paid": dividends_paid,
    }


async def refresh_company_snapshots(
    session: AsyncSession,
    tickers: Iterable[str] | None,
    as_of_date: date,
) -> None:
    ticker_query = select(Ticker)
    if tickers:
        ticker_query = ticker_query.where(Ticker.symbol.in_(list(tickers)))
    ticker_rows = (await session.execute(ticker_query)).scalars().all()

    ticker_map = {ticker.symbol: ticker.id for ticker in ticker_rows}
    if not ticker_map:
        return

    stmt = (
        select(Ticker.symbol, FinancialStatement)
        .join(FinancialStatement, FinancialStatement.ticker_id == Ticker.id)
        .where(
            Ticker.symbol.in_(list(ticker_map.keys())),
            FinancialStatement.report_date <= as_of_date,
            FinancialStatement.period_type == PeriodType.QUARTERLY,
        )
        .order_by(Ticker.symbol, FinancialStatement.report_date.desc())
    )
    result = await session.execute(stmt)
    rows = result.all()

    grouped: dict[str, list[FinancialStatement]] = defaultdict(list)
    for symbol, statement in rows:
        grouped[symbol].append(statement)

    snapshots: list[dict[str, object]] = []
    for symbol, ticker_id in ticker_map.items():
        statements = grouped.get(symbol, [])
        latest = _latest_statement(statements)

        if latest:
            snapshots.append(
                _build_snapshot_row(
                    ticker_id=ticker_id,
                    snapshot_type=SnapshotType.LATEST,
                    as_of_date=as_of_date,
                    period_end_date=latest.report_date,
                    revenue=latest.revenue,
                    net_income=latest.net_income,
                    ebitda=latest.ebitda,
                    operating_cash_flow=latest.operating_cash_flow,
                    capex=latest.capex,
                    dividends_paid=latest.dividends_paid,
                )
            )

        ltm_revenue = _sum_quarters(statements, "revenue")
        ltm_net_income = _sum_quarters(statements, "net_income")
        ltm_ebitda = _sum_quarters(statements, "ebitda")
        ltm_ocf = _sum_quarters(statements, "operating_cash_flow")
        ltm_capex = _sum_quarters(statements, "capex")
        ltm_dividends = _sum_quarters(statements, "dividends_paid")

        if any(
            value is not None
            for value in (
                ltm_revenue,
                ltm_net_income,
                ltm_ebitda,
                ltm_ocf,
                ltm_capex,
                ltm_dividends,
            )
        ):
            snapshots.append(
                _build_snapshot_row(
                    ticker_id=ticker_id,
                    snapshot_type=SnapshotType.LTM,
                    as_of_date=as_of_date,
                    period_end_date=latest.report_date if latest else None,
                    revenue=ltm_revenue,
                    net_income=ltm_net_income,
                    ebitda=ltm_ebitda,
                    operating_cash_flow=ltm_ocf,
                    capex=ltm_capex,
                    dividends_paid=ltm_dividends,
                )
            )

    if not snapshots:
        return

    insert_stmt = insert(CompanyFundamentalsSnapshot).values(snapshots)
    update_fields = {
        "as_of_date": insert_stmt.excluded.as_of_date,
        "period_end_date": insert_stmt.excluded.period_end_date,
        "revenue": insert_stmt.excluded.revenue,
        "net_income": insert_stmt.excluded.net_income,
        "ebitda": insert_stmt.excluded.ebitda,
        "operating_cash_flow": insert_stmt.excluded.operating_cash_flow,
        "capex": insert_stmt.excluded.capex,
        "dividends_paid": insert_stmt.excluded.dividends_paid,
    }
    stmt = insert_stmt.on_conflict_do_update(
        index_elements=["ticker_id", "snapshot_type"],
        set_=update_fields,
    )
    await session.execute(stmt)
    await session.commit()
