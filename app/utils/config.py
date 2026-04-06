from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()


@dataclass(slots=True)
class Settings:
    database_path: Path = Path(os.getenv("AVITO_DB_PATH", "data/avito.sqlite3"))
    export_dir: Path = Path(os.getenv("AVITO_EXPORT_DIR", "exports"))
    debug_dump_dir: Path = Path(os.getenv("AVITO_DEBUG_DUMP_DIR", "data/debug_html"))
    storage_state_path: Path = Path(os.getenv("AVITO_STORAGE_STATE_PATH", "data/storage_state.json"))
    log_level: str = os.getenv("AVITO_LOG_LEVEL", "INFO")
    browser_headless: bool = os.getenv("AVITO_HEADLESS", "true").lower() in {"1", "true", "yes", "on"}
    browser_timeout_ms: int = int(os.getenv("AVITO_BROWSER_TIMEOUT_MS", "45000"))
    min_delay_ms: int = int(os.getenv("AVITO_MIN_DELAY_MS", "3000"))
    max_delay_ms: int = int(os.getenv("AVITO_MAX_DELAY_MS", "8000"))
    max_retries: int = int(os.getenv("AVITO_MAX_RETRIES", "2"))
    base_backoff_seconds: int = int(os.getenv("AVITO_BASE_BACKOFF_SECONDS", "60"))
    respect_robots: bool = os.getenv("AVITO_RESPECT_ROBOTS", "true").lower() in {"1", "true", "yes", "on"}
    user_agent: str = os.getenv(
        "AVITO_USER_AGENT",
        "AvitoResearchBot/0.1 (+contact: local-operator) Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    )


settings = Settings()
