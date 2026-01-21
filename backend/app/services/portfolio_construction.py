"""Portfolio construction and weighting logic for IndexLab."""

from __future__ import annotations

import ast
import operator
from typing import Mapping, Sequence


class FormulaError(ValueError):
    """Raised when a custom weighting formula is invalid."""


_ALLOWED_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}
_ALLOWED_UNARYOPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _safe_eval_expression(expression: str, variables: Mapping[str, float]) -> float:
    try:
        parsed = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise FormulaError("Invalid formula syntax") from exc

    def _eval_node(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval_node(node.body)
        if isinstance(node, ast.BinOp):
            op_type = type(node.op)
            if op_type not in _ALLOWED_BINOPS:
                raise FormulaError("Unsupported operator in formula")
            left = _eval_node(node.left)
            right = _eval_node(node.right)
            return _ALLOWED_BINOPS[op_type](left, right)
        if isinstance(node, ast.UnaryOp):
            op_type = type(node.op)
            if op_type not in _ALLOWED_UNARYOPS:
                raise FormulaError("Unsupported unary operator in formula")
            return _ALLOWED_UNARYOPS[op_type](_eval_node(node.operand))
        if isinstance(node, ast.Name):
            return float(variables.get(node.id, 0.0))
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        raise FormulaError("Unsupported expression in formula")

    return float(_eval_node(parsed))


def _normalize_weights(scores: Mapping[str, float]) -> dict[str, float]:
    sanitized = {ticker: max(0.0, float(value)) for ticker, value in scores.items()}
    total = sum(sanitized.values())
    if total <= 0:
        count = len(scores)
        if count == 0:
            return {}
        equal_weight = 1.0 / count
        return {ticker: equal_weight for ticker in scores}
    return {ticker: value / total for ticker, value in sanitized.items()}


def build_weights(
    tickers: Sequence[str],
    method: str,
    metrics_by_ticker: Mapping[str, Mapping[str, float]] | None = None,
    metric: str | None = None,
    formula: str | None = None,
) -> dict[str, float]:
    """Compute weights for a ticker universe using the selected method."""
    if not tickers:
        return {}

    metrics_by_ticker = metrics_by_ticker or {}
    method = method.lower()

    if method == "equal":
        equal_weight = 1.0 / len(tickers)
        return {ticker: equal_weight for ticker in tickers}

    if method == "fundamental":
        if not metric:
            raise FormulaError("Fundamental weighting requires a metric name")
        scores = {
            ticker: float(metrics_by_ticker.get(ticker, {}).get(metric, 0.0))
            for ticker in tickers
        }
        return _normalize_weights(scores)

    if method == "custom":
        if not formula:
            raise FormulaError("Custom weighting requires a formula")
        scores: dict[str, float] = {}
        for ticker in tickers:
            variables = metrics_by_ticker.get(ticker, {})
            scores[ticker] = _safe_eval_expression(formula, variables)
        return _normalize_weights(scores)

    raise FormulaError(f"Unsupported weighting method: {method}")
