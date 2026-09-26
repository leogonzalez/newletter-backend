"""Shared model enums."""

from __future__ import annotations

from enum import Enum


class PeriodType(str, Enum):
    ANNUAL = "annual"
    QUARTERLY = "quarterly"


class SnapshotType(str, Enum):
    LATEST = "latest"
    LTM = "ltm"
