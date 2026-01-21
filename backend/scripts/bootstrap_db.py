from __future__ import annotations

import asyncio
from pathlib import Path
import sys

from alembic import command
from alembic.config import Config

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.append(str(BACKEND_DIR))

from app.core.config import get_database_url  # noqa: E402
from scripts.seed_sample_data import seed  # noqa: E402


def run_migrations() -> None:
    config_path = BACKEND_DIR / "alembic.ini"
    alembic_cfg = Config(str(config_path))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", get_database_url())
    command.upgrade(alembic_cfg, "head")


def main() -> None:
    run_migrations()
    asyncio.run(seed())


if __name__ == "__main__":
    main()
