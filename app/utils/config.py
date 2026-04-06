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
    log_level: str = os.getenv("AVITO_LOG_LEVEL", "INFO")
    browser_headless: bool = os.getenv("AVITO_HEADLESS", "true").lower() in {"1", "true", "yes", "on"}
    browser_timeout_ms: int = int(os.getenv("AVITO_BROWSER_TIMEOUT_MS", "45000"))
    user_agent: str = os.getenv(
        "AVITO_USER_AGENT",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    )


settings = Settings()
