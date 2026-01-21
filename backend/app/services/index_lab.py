"""IndexLab orchestration for rebalance previews."""

from __future__ import annotations

from datetime import date
from typing import Mapping, Sequence

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import IndexConstituent, Ticker
from app.services.metrics_service import build_layer3_metrics
from app.services.portfolio_construction import FormulaError, build_weights
from app.services.rebalance_analysis import compute_rebalance_analysis


async def _get_index_tickers(
    session: AsyncSession,
    index_id: int,
    as_of_date: date,
) -> list[str]:
    stmt = (
        select(Ticker.symbol)
        .join(IndexConstituent, IndexConstituent.ticker_id == Ticker.id)
        .where(
            IndexConstituent.index_id == index_id,
            IndexConstituent.date_added <= as_of_date,
            or_(IndexConstituent.date_removed.is_(None), IndexConstituent.date_removed > as_of_date),
        )
        .order_by(Ticker.symbol)
    )
    result = await session.execute(stmt)
    return [row[0] for row in result.fetchall()]


def _ensure_universe(
    base_index_id: int | None,
    tickers: Sequence[str] | None,
) -> None:
    if base_index_id is None and not tickers:
        raise ValueError("Provide base_index_id or tickers")


def _map_weights_to_list(weights: Mapping[str, float]) -> list[dict[str, float]]:
    return [
        {"ticker": ticker, "weight": float(weight)}
        for ticker, weight in sorted(weights.items())
    ]


async def build_rebalance_preview(
    session: AsyncSession,
    base_index_id: int | None,
    tickers: Sequence[str] | None,
    as_of_date: date,
    previous_date: date | None,
    weighting_method: str,
    metric: str | None,
    formula: str | None,
    metrics: Mapping[str, Mapping[str, float]] | None,
    previous_weights: Mapping[str, float] | None = None,
) -> dict[str, object]:
    _ensure_universe(base_index_id, tickers)

    universe = list(tickers or [])
    if base_index_id is not None:
        universe = await _get_index_tickers(session, base_index_id, as_of_date)

    metrics_by_ticker = metrics or {}
    requires_metrics = weighting_method in {"fundamental", "custom"}
    if requires_metrics and len(metrics_by_ticker) < len(universe):
        computed_metrics = await build_layer3_metrics(session, universe, as_of_date)
        metrics_by_ticker = {**computed_metrics, **metrics_by_ticker}

    if requires_metrics and not metrics_by_ticker:
        raise ValueError("No metrics available for custom/fundamental weighting")

    weights = build_weights(
        universe,
        method=weighting_method,
        metrics_by_ticker=metrics_by_ticker,
        metric=metric,
        formula=formula,
    )

    if previous_weights is not None:
        prev_weights_map = {ticker: float(weight) for ticker, weight in previous_weights.items()}
    elif previous_date and base_index_id is not None:
        previous_universe = await _get_index_tickers(session, base_index_id, previous_date)
        if requires_metrics:
            previous_metrics = await build_layer3_metrics(session, previous_universe, previous_date)
        else:
            previous_metrics = {}
        prev_weights_map = build_weights(
            previous_universe,
            method=weighting_method,
            metrics_by_ticker=previous_metrics,
            metric=metric,
            formula=formula,
        )
    else:
        prev_weights_map = {}

    analysis = compute_rebalance_analysis(prev_weights_map, weights)

    return {
        "weights": _map_weights_to_list(weights),
        "analysis": analysis,
    }


__all__ = ["FormulaError", "build_rebalance_preview"]
