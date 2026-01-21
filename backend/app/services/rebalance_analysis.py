"""Rebalance analysis utilities."""

from __future__ import annotations

from typing import Mapping


def compute_rebalance_analysis(
    previous_weights: Mapping[str, float],
    new_weights: Mapping[str, float],
    top_n: int = 10,
) -> dict[str, object]:
    """Compute turnover and highlight changes between two weight sets."""
    previous_weights = {ticker: float(weight) for ticker, weight in previous_weights.items()}
    new_weights = {ticker: float(weight) for ticker, weight in new_weights.items()}

    all_tickers = set(previous_weights) | set(new_weights)

    additions = sorted(ticker for ticker in new_weights if ticker not in previous_weights)
    removals = sorted(ticker for ticker in previous_weights if ticker not in new_weights)

    changes = []
    for ticker in all_tickers:
        prev = previous_weights.get(ticker, 0.0)
        new = new_weights.get(ticker, 0.0)
        if prev == 0.0 and new == 0.0:
            continue
        changes.append(
            {
                "ticker": ticker,
                "previous_weight": prev,
                "new_weight": new,
                "delta": new - prev,
            }
        )

    turnover = 0.5 * sum(abs(item["delta"]) for item in changes)
    top_increases = sorted(changes, key=lambda item: item["delta"], reverse=True)[:top_n]
    top_decreases = sorted(changes, key=lambda item: item["delta"])[:top_n]

    return {
        "turnover": turnover,
        "additions": additions,
        "removals": removals,
        "top_increases": top_increases,
        "top_decreases": top_decreases,
    }
