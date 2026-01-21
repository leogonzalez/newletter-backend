"""Configuration helpers for IndexLab."""

from __future__ import annotations

import os


DEFAULT_DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/indexlab"


def get_database_url() -> str:
    """Return the async database URL, falling back to a local default."""
    return os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
