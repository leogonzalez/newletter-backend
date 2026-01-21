"""Layer 3 valuation and ratio calculations."""

from __future__ import annotations

import math
from decimal import Decimal
from typing import Any, Mapping

Number = float | int | Decimal


def _to_float(value: Number | None) -> float | None:
    if value is None:
        return None
    return float(value)


def _safe_divide(numerator: Number | None, denominator: Number | None) -> float | None:
    if numerator is None or denominator in (None, 0, 0.0):
        return None
    return float(numerator) / float(denominator)


def _clean_metrics(metrics: Mapping[str, float | None]) -> dict[str, float]:
    cleaned: dict[str, float] = {}
    for key, value in metrics.items():
        if value is None:
            continue
        if isinstance(value, float) and not math.isfinite(value):
            continue
        cleaned[key] = float(value)
    return cleaned


def compute_company_metrics(raw: Mapping[str, Any]) -> dict[str, float]:
    """Compute valuation ratios and returns from raw statement + price data."""
    price = _to_float(raw.get("price"))
    shares_outstanding = _to_float(raw.get("shares_outstanding"))
    net_income = _to_float(raw.get("net_income"))
    total_equity = _to_float(raw.get("total_equity"))
    total_assets = _to_float(raw.get("total_assets"))
    total_liabilities = _to_float(raw.get("total_liabilities"))
    operating_cash_flow = _to_float(raw.get("operating_cash_flow"))
    capex = _to_float(raw.get("capex"))
    revenue = _to_float(raw.get("revenue"))
    ebit = _to_float(raw.get("ebit"))
    pre_tax_income = _to_float(raw.get("pre_tax_income"))
    ebitda = _to_float(raw.get("ebitda"))
    enterprise_value = _to_float(raw.get("enterprise_value"))

    free_cash_flow = None
    if operating_cash_flow is not None and capex is not None:
        free_cash_flow = operating_cash_flow - capex

    eps = _safe_divide(net_income, shares_outstanding)
    book_per_share = _safe_divide(total_equity, shares_outstanding)
    fcf_per_share = _safe_divide(free_cash_flow, shares_outstanding)

    pe = _safe_divide(price, eps)
    pb = _safe_divide(price, book_per_share)
    p_fcf = _safe_divide(price, fcf_per_share)
    ev_ebitda = _safe_divide(enterprise_value, ebitda)

    market_cap = None
    if price is not None and shares_outstanding is not None:
        market_cap = price * shares_outstanding

    fcf_yield = _safe_divide(free_cash_flow, market_cap)

    roe = _safe_divide(net_income, total_equity)
    roa = _safe_divide(net_income, total_assets)

    invested_capital = None
    if total_equity is not None and total_liabilities is not None:
        invested_capital = total_equity + total_liabilities
    roic = _safe_divide(net_income, invested_capital)

    tax_burden = _safe_divide(net_income, pre_tax_income)
    interest_burden = _safe_divide(pre_tax_income, ebit)
    ebit_margin = _safe_divide(ebit, revenue)
    asset_turnover = _safe_divide(revenue, total_assets)
    leverage = _safe_divide(total_assets, total_equity)

    dupont_roe = None
    if None not in (tax_burden, interest_burden, ebit_margin, asset_turnover, leverage):
        dupont_roe = tax_burden * interest_burden * ebit_margin * asset_turnover * leverage

    return _clean_metrics(
        {
            "pe": pe,
            "pb": pb,
            "p_fcf": p_fcf,
            "ev_ebitda": ev_ebitda,
            "fcf_yield": fcf_yield,
            "roe": roe,
            "roa": roa,
            "roic": roic,
            "tax_burden": tax_burden,
            "interest_burden": interest_burden,
            "ebit_margin": ebit_margin,
            "asset_turnover": asset_turnover,
            "leverage": leverage,
            "dupont_roe": dupont_roe,
        }
    )
