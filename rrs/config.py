from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class AppConfig(BaseModel):
    """Application configuration loaded from .env and process environment."""

    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    rss_feed_url: str = Field(alias="RSS_FEED_URL")
    telegram_bot_token: str = Field(default="", alias="TELEGRAM_BOT_TOKEN")
    telegram_chat_id: str = Field(default="", alias="TELEGRAM_CHAT_ID")
    database_path: Path = Field(default=Path("data/rrs.db"), alias="DATABASE_PATH")
    poll_interval_seconds: int = Field(default=300, alias="POLL_INTERVAL_SECONDS")
    request_timeout_seconds: int = Field(default=15, alias="REQUEST_TIMEOUT_SECONDS")
    dry_run: bool = Field(default=True, alias="DRY_RUN")


def _read_env_file(env_path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    if not env_path.exists():
        return data

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        data[key.strip()] = value.strip().strip("\"'")
    return data


def load_config(env_path: Path | None = None) -> AppConfig:
    """Load configuration from .env first, then override with OS environment."""

    resolved_env_path = env_path or Path(".env")
    file_values = _read_env_file(resolved_env_path)
    merged_values = {**file_values, **os.environ}
    return AppConfig.model_validate(merged_values)

