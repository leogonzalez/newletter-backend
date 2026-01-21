"""IndexLab API schemas."""

from __future__ import annotations

from datetime import date
from enum import Enum

from pydantic import BaseModel


class WeightingMethod(str, Enum):
    EQUAL = "equal"
    FUNDAMENTAL = "fundamental"
    CUSTOM = "custom"


class WeightingConfig(BaseModel):
    method: WeightingMethod
    metric: str | None = None
    formula: str | None = None


class RebalanceRequest(BaseModel):
    base_index_id: int | None = None
    tickers: list[str] | None = None
    as_of_date: date
    previous_date: date | None = None
    weighting: WeightingConfig
    metrics: dict[str, dict[str, float]] | None = None
    previous_weights: dict[str, float] | None = None


class WeightEntry(BaseModel):
    ticker: str
    weight: float


class WeightChange(BaseModel):
    ticker: str
    previous_weight: float
    new_weight: float
    delta: float


class RebalanceAnalysis(BaseModel):
    turnover: float
    additions: list[str]
    removals: list[str]
    top_increases: list[WeightChange]
    top_decreases: list[WeightChange]


class RebalanceResponse(BaseModel):
    as_of_date: date
    previous_date: date | None = None
    weights: list[WeightEntry]
    analysis: RebalanceAnalysis
