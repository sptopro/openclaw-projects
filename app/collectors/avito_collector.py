from __future__ import annotations

import asyncio
import logging
from collections.abc import Iterable
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from app.collectors.browser import create_page
from app.models.dto import ListingDTO
from app.parsers.avito_parser import AvitoParser
from app.utils.config import Settings


class AvitoCollector:
    def __init__(self, settings: Settings, logger: logging.Logger) -> None:
        self.settings = settings
        self.logger = logger
        self.parser = AvitoParser()

    async def collect(self, search_url: str, pages: int, detailed: bool = False) -> list[ListingDTO]:
        listings_by_id: dict[str, ListingDTO] = {}

        async with create_page(self.settings) as (_, _, page):
            for page_number in range(1, pages + 1):
                paged_url = self._build_paged_url(search_url, page_number)
                self.logger.info("Loading catalog page %s: %s", page_number, paged_url)
                await page.goto(paged_url, wait_until="domcontentloaded")
                await page.wait_for_load_state("networkidle")
                await self._dismiss_banners(page)
                html = await page.content()

                parsed_items = self.parser.parse_catalog(html)
                self.logger.info("Parsed %s unique items on page %s", len(parsed_items), page_number)

                for item in parsed_items:
                    listings_by_id[item.item_id] = item

            if detailed:
                self.logger.info("Detailed mode is enabled; visiting %s item pages", len(listings_by_id))
                for index, item in enumerate(list(listings_by_id.values()), start=1):
                    self.logger.info("[%s/%s] Loading item: %s", index, len(listings_by_id), item.url)
                    try:
                        await page.goto(item.url, wait_until="domcontentloaded")
                        await page.wait_for_load_state("networkidle")
                        detail_html = await page.content()
                        listings_by_id[item.item_id] = self.parser.enrich_listing(item, detail_html)
                        await asyncio.sleep(1)
                    except Exception as exc:  # noqa: BLE001
                        self.logger.warning("Failed to enrich %s: %s", item.url, exc)

        return list(listings_by_id.values())

    @staticmethod
    def _build_paged_url(url: str, page_number: int) -> str:
        parts = urlparse(url)
        query = parse_qs(parts.query)
        query["p"] = [str(page_number)]
        return urlunparse(parts._replace(query=urlencode(query, doseq=True)))

    async def _dismiss_banners(self, page) -> None:
        selectors: Iterable[str] = (
            "button[data-marker='modal-close']",
            "button[aria-label='Закрыть']",
            "[data-marker='popup-location/close']",
        )
        for selector in selectors:
            try:
                await page.locator(selector).first.click(timeout=1500)
                self.logger.debug("Dismissed popup using selector: %s", selector)
                await asyncio.sleep(0.5)
            except Exception:  # noqa: BLE001
                continue
