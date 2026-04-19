from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    report_dir: Path
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str


def load_settings(env_path: str | None = None) -> Settings:
    """Load local settings from `.env` and fall back to sane defaults."""
    load_dotenv(env_path)

    return Settings(
        data_dir=Path(os.getenv("DATA_DIR", "data")),
        report_dir=Path(os.getenv("REPORT_DIR", "reports")),
        db_host=os.getenv("DB_HOST", "localhost"),
        db_port=int(os.getenv("DB_PORT", "3306")),
        db_name=os.getenv("DB_NAME", "food_delivery"),
        db_user=os.getenv("DB_USER", "root"),
        db_password=os.getenv("DB_PASSWORD", ""),
    )


def build_mysql_url(settings: Settings) -> str:
    password = settings.db_password
    auth = settings.db_user if not password else f"{settings.db_user}:{password}"
    return f"mysql+pymysql://{auth}@{settings.db_host}:{settings.db_port}/{settings.db_name}"

