from __future__ import annotations

import argparse
import asyncio
from datetime import datetime
from pathlib import Path


def positive_int(value: str) -> int:
    try:
        parsed_value = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("pages must be an integer greater than or equal to 1") from exc

    if parsed_value < 1:
        raise argparse.ArgumentTypeError("pages must be greater than or equal to 1")

    return parsed_value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Avito scraper MVP without official API",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("search_url", help="Avito search result URL")
    parser.add_argument("--pages", type=positive_int, default=1, help="Number of search pages to scrape")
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


def parse_args() -> argparse.Namespace:
    return build_parser().parse_args()


async def run(args: argparse.Namespace) -> None:
    try:
        from app.collectors.avito_collector import AvitoCollector
        from app.storage.sqlite_repo import SQLiteRepository
        from app.utils.config import settings
        from app.utils.logger import setup_logger
    except ModuleNotFoundError as exc:
        missing_module = exc.name or "unknown dependency"
        raise SystemExit(
            "Missing runtime dependency: "
            f"{missing_module}. Install project requirements and browser binaries first: "
            "`pip install -r requirements.txt && playwright install chromium`"
        ) from exc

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


def main() -> None:
    args = parse_args()
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
