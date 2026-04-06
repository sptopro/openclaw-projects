from __future__ import annotations

import asyncio
import logging
import random
import urllib.robotparser
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from app.collectors.browser import create_page
from app.models.dto import ListingDTO
from app.parsers.avito_parser import AvitoParser, PageState
from app.utils.config import Settings


class AvitoCollector:
    def __init__(self, settings: Settings, logger: logging.Logger) -> None:
        self.settings = settings
        self.logger = logger
        self.parser = AvitoParser()
        self._robots_cache: dict[str, urllib.robotparser.RobotFileParser] = {}
        self._host_cooldowns: dict[str, float] = {}

    async def collect(self, search_url: str, pages: int, detailed: bool = False) -> list[ListingDTO]:
        listings_by_id: dict[str, ListingDTO] = {}

        async with create_page(self.settings) as (_, _, page):
            for page_number in range(1, pages + 1):
                paged_url = self._build_paged_url(search_url, page_number)
                self.logger.info("Loading catalog page %s: %s", page_number, paged_url)
                html = await self._load_html(page, paged_url)
                await self._dismiss_banners(page)
                html = await page.content()

                page_state = self.parser.detect_page_state(html)
                if page_state is not PageState.OK:
                    dump_path = self._dump_html(f"catalog_page_{page_number}_{page_state}", html)
                    self.logger.warning(
                        "Catalog page %s looks like %s instead of SERP HTML; dump saved to %s",
                        page_number,
                        page_state,
                        dump_path,
                    )
                    break

                if not self.parser.has_catalog_content(html):
                    dump_path = self._dump_html(f"catalog_page_{page_number}_unexpected", html)
                    self.logger.warning(
                        "Catalog page %s loaded but expected listing containers were not found; dump saved to %s",
                        page_number,
                        dump_path,
                    )
                    break

                parsed_items = self.parser.parse_catalog(html)
                self.logger.info("Parsed %s unique items on page %s", len(parsed_items), page_number)

                if not parsed_items:
                    dump_path = self._dump_html(f"catalog_page_{page_number}_empty_parse", html)
                    self.logger.warning(
                        "Catalog page %s produced zero listings after parsing; raw HTML saved to %s",
                        page_number,
                        dump_path,
                    )
                    break

                for item in parsed_items:
                    listings_by_id[item.item_id] = item

            if detailed:
                self.logger.info("Detailed mode is enabled; visiting %s item pages", len(listings_by_id))
                for index, item in enumerate(list(listings_by_id.values()), start=1):
                    self.logger.info("[%s/%s] Loading item: %s", index, len(listings_by_id), item.url)
                    try:
                        detail_html = await self._load_html(page, item.url)
                        page_state = self.parser.detect_page_state(detail_html)
                        if page_state is not PageState.OK:
                            dump_path = self._dump_html(f"detail_{item.item_id}_{page_state}", detail_html)
                            self.logger.warning(
                                "Skipping detail %s because page looks like %s; dump saved to %s",
                                item.url,
                                page_state,
                                dump_path,
                            )
                            await asyncio.sleep(2)
                            continue

                        if not self.parser.has_detail_content(detail_html):
                            dump_path = self._dump_html(f"detail_{item.item_id}_unexpected", detail_html)
                            self.logger.warning(
                                "Skipping detail %s because expected detail markers were not found; dump saved to %s",
                                item.url,
                                dump_path,
                            )
                            await asyncio.sleep(2)
                            continue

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

    async def _load_html(self, page, url: str) -> str:
        parsed = urlparse(url)
        host = parsed.netloc
        await self._respect_host_cooldown(host)
        await self._apply_navigation_delay()

        if self.settings.respect_robots and not await self._is_allowed_by_robots(url):
            raise RuntimeError(f"Blocked by robots.txt policy: {url}")

        attempt = 0
        while True:
            attempt += 1
            response = await page.goto(url, wait_until="domcontentloaded")
            status = response.status if response is not None else None
            if status is not None and status >= 400:
                self.logger.warning("Received HTTP %s for %s", status, url)

            try:
                await page.wait_for_load_state("networkidle", timeout=min(self.settings.browser_timeout_ms, 10_000))
            except Exception:  # noqa: BLE001
                self.logger.debug("networkidle was not reached for %s; continuing with current DOM", url)

            html = await page.content()
            title = await page.title()
            page_state = self.parser.detect_page_state(html)
            self.logger.info("Navigation diagnostics: url=%s final_url=%s status=%s title=%r state=%s", url, page.url, status, title, page_state)

            if status == 429 or page_state in {PageState.CAPTCHA, PageState.RATE_LIMIT, PageState.BLOCKED}:
                dump_path = self._dump_html(f"response_{host}_{page_state or status}", html)
                screenshot_path = await self._dump_screenshot(page, f"response_{host}_{page_state or status}")
                self.logger.warning("Protective response detected for %s; html=%s screenshot=%s", url, dump_path, screenshot_path)
                await self._trip_cooldown(host, attempt, response)
                if attempt > self.settings.max_retries:
                    return html
                continue

            return html

    def _dump_html(self, label: str, html: str) -> Path:
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        safe_label = "".join(char if char.isalnum() or char in {"-", "_"} else "_" for char in label)
        target = self.settings.debug_dump_dir / f"{timestamp}_{safe_label}.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8")
        return target

    async def _dump_screenshot(self, page, label: str) -> Path:
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        safe_label = "".join(char if char.isalnum() or char in {"-", "_"} else "_" for char in label)
        target = self.settings.debug_dump_dir / f"{timestamp}_{safe_label}.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            await page.screenshot(path=str(target), full_page=True)
        except Exception:  # noqa: BLE001
            pass
        return target

    async def _apply_navigation_delay(self) -> None:
        delay_ms = random.randint(self.settings.min_delay_ms, max(self.settings.min_delay_ms, self.settings.max_delay_ms))
        await asyncio.sleep(delay_ms / 1000)

    async def _respect_host_cooldown(self, host: str) -> None:
        now = asyncio.get_running_loop().time()
        cooldown_until = self._host_cooldowns.get(host, 0.0)
        if cooldown_until > now:
            sleep_for = cooldown_until - now
            self.logger.warning("Host %s is in cooldown for %.1f seconds", host, sleep_for)
            await asyncio.sleep(sleep_for)

    async def _trip_cooldown(self, host: str, attempt: int, response) -> None:
        retry_after = None
        if response is not None:
            retry_after = response.headers.get("retry-after")
        if retry_after and retry_after.isdigit():
            backoff_seconds = int(retry_after)
        else:
            backoff_seconds = self.settings.base_backoff_seconds * (2 ** max(0, attempt - 1))
        self._host_cooldowns[host] = asyncio.get_running_loop().time() + backoff_seconds
        self.logger.warning("Applied cooldown %.1fs for host %s", float(backoff_seconds), host)
        await asyncio.sleep(backoff_seconds)

    async def _is_allowed_by_robots(self, url: str) -> bool:
        parsed = urlparse(url)
        base = f"{parsed.scheme}://{parsed.netloc}"
        parser = self._robots_cache.get(base)
        if parser is None:
            parser = urllib.robotparser.RobotFileParser()
            parser.set_url(f"{base}/robots.txt")
            try:
                parser.read()
            except Exception as exc:  # noqa: BLE001
                self.logger.warning("Failed to read robots.txt for %s: %s", base, exc)
            self._robots_cache[base] = parser
        return parser.can_fetch(self.settings.user_agent, url)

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
