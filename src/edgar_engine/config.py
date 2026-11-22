"""Paths and runtime settings.

The SEC contact string is read only from the SEC_USER_AGENT environment variable
(optionally loaded from a local, git-ignored .env file). It is never logged.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
DB_PATH = DATA_DIR / "edgar.db"
REPORTS_DIR = PROJECT_ROOT / "reports"

PLACEHOLDER_USER_AGENT = "Your Name your@email.com"

# SEC fair-access cap is 10 requests/second; stay below it.
MAX_REQUESTS_PER_SECOND = 8.0


class ConfigError(RuntimeError):
    """Raised when required configuration is missing."""


def get_user_agent(env_file: Path | None = PROJECT_ROOT / ".env") -> str:
    if env_file is not None:
        load_dotenv(env_file, override=False)
    user_agent = os.environ.get("SEC_USER_AGENT", "").strip()
    if not user_agent or user_agent == PLACEHOLDER_USER_AGENT:
        raise ConfigError(
            "SEC_USER_AGENT is not set. Copy .env.example to .env and replace the "
            "placeholder with a name and contact email."
        )
    return user_agent
