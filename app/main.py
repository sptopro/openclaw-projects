from __future__ import annotations

import argparse
import asyncio
from datetime import datetime
from pathlib import Path

from app.collectors.avito_collector import AvitoCollector
from app.storage.sqlite_repo import SQLiteRepository
from app.utils.config import settings
from app.utils.logger import setup_logger


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Avito scraper MVP without official API")
    parser.add_argument("search_url", help="Avito search result URL")
    parser.add_argument("--pages", type=int, default=1, help="Number of search pages to scrape")
    parser.add_argument(
        "--detailed",
        action="store_true",
        help="Visit each listing page to collect seller_name and description",
    )
    parser.add_argument(
        "--export",
        type=Path,
        default=None,
        help="CSV export path. Defaults to exports/avito_export_<timestamp>.csv",
    )
    return parser


async def run() -> None:
    args = build_parser().parse_args()
    logger = setup_logger(settings.log_level)
    collector = AvitoCollector(settings=settings, logger=logger)
    repository = SQLiteRepository(database_path=settings.database_path)
    repository.create_schema()

    try:
        listings = await collector.collect(args.search_url, pages=args.pages, detailed=args.detailed)
        repository.upsert_many(listings)

        export_path = args.export or settings.export_dir / f"avito_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        csv_path = repository.export_to_csv(export_path)

        logger.info("Collected %s listings", len(listings))
        logger.info("SQLite database: %s", settings.database_path)
        logger.info("CSV export: %s", csv_path)
    finally:
        repository.close()


if __name__ == "__main__":
    asyncio.run(run())
