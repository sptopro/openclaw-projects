from __future__ import annotations

import sys
import types
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

playwright_module = types.ModuleType("playwright")
playwright_async_api_module = types.ModuleType("playwright.async_api")
playwright_async_api_module.Browser = object
playwright_async_api_module.BrowserContext = object
playwright_async_api_module.Page = object
playwright_async_api_module.async_playwright = object()
dotenv_module = types.ModuleType("dotenv")
dotenv_module.load_dotenv = lambda: None

sys.modules.setdefault("playwright", playwright_module)
sys.modules.setdefault("playwright.async_api", playwright_async_api_module)
sys.modules.setdefault("dotenv", dotenv_module)

from app.collectors.avito_collector import AvitoCollector
from app.main import build_parser, positive_int
from app.models.dto import ListingDTO
from app.parsers.avito_parser import AvitoParser
from app.utils.config import Settings


CATALOG_HTML = """
<html>
  <body>
    <div data-marker="item" data-item-id="123456789">
      <a href="/moskva/telefony/iphone_15_123456789">Ссылка</a>
      <h3>  iPhone   15  128GB </h3>
      <div data-marker="item-price"> 120 000 ₽ </div>
      <div data-marker="item-location"> Москва </div>
      <div data-marker="item-date"> Сегодня 12:00 </div>
    </div>

    <div data-marker="item">
      <a href="/moskva/telefony/iphone_15_123456789?context=H4sIA">Дубликат</a>
      <div data-marker="item-price">119 000 ₽</div>
    </div>

    <article data-marker="item" data-id="555777">
      <a href="https://www.avito.ru/spb/noutbuki/macbook_555777">MacBook</a>
      <div itemprop="name"> MacBook Air M2 </div>
      <meta itemprop="price" content="89990" />
      <div class="geo-root">Санкт-Петербург</div>
      <time>вчера</time>
    </article>
  </body>
</html>
"""

DETAIL_HTML = """
<html>
  <body>
    <h1>iPhone 15 Pro</h1>
    <div data-marker="item-view/item-price">130 000 ₽</div>
    <div data-marker="item-view/item-address">Москва, м. Тверская</div>
    <div data-marker="seller-info/name">Михаил</div>
    <section data-marker="item-view/item-description">
      Отличное состояние, без сколов.
    </section>
    <div data-marker="item-view/item-date">Сегодня 13:45</div>
  </body>
</html>
"""

CAPTCHA_HTML = """
<html>
  <body>
    <h1>Подтвердите, что вы не робот</h1>
    <form action="/captcha"></form>
  </body>
</html>
"""


class ParserTests(unittest.TestCase):
    def setUp(self) -> None:
        self.parser = AvitoParser()

    def test_parse_catalog_extracts_and_deduplicates_items(self) -> None:
        items = self.parser.parse_catalog(CATALOG_HTML)

        self.assertEqual(len(items), 2)
        by_id = {item.item_id: item for item in items}

        first = by_id["123456789"]
        self.assertEqual(first.title, "Дубликат")
        self.assertEqual(first.price, "119 000 ₽")
        self.assertEqual(first.url, "https://www.avito.ru/moskva/telefony/iphone_15_123456789?context=H4sIA")
        self.assertIsNone(first.location)
        self.assertIsNone(first.published_at)

        second = by_id["555777"]
        self.assertEqual(second.title, "MacBook Air M2")
        self.assertEqual(second.price, "89990")
        self.assertEqual(second.location, "Санкт-Петербург")
        self.assertEqual(second.published_at, "вчера")

    def test_enrich_listing_overrides_detail_fields(self) -> None:
        base = ListingDTO(
            item_id="123456789",
            title="Old title",
            price="100 000 ₽",
            url="https://www.avito.ru/moskva/telefony/iphone_15_123456789",
            location="Москва",
            seller_name=None,
            published_at="Сегодня",
            description=None,
            scraped_at=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
        )

        enriched = self.parser.enrich_listing(base, DETAIL_HTML)

        self.assertEqual(enriched.title, "iPhone 15 Pro")
        self.assertEqual(enriched.price, "130 000 ₽")
        self.assertEqual(enriched.location, "Москва, м. Тверская")
        self.assertEqual(enriched.seller_name, "Михаил")
        self.assertEqual(enriched.published_at, "Сегодня 13:45")
        self.assertIn("Отличное состояние", enriched.description or "")

    def test_parse_catalog_returns_no_items_for_captcha_page(self) -> None:
        self.assertEqual(self.parser.parse_catalog(CAPTCHA_HTML), [])


class CollectorTests(unittest.IsolatedAsyncioTestCase):
    async def test_apply_navigation_delay_uses_configured_bounds(self) -> None:
        settings = Settings(min_delay_ms=1, max_delay_ms=1)
        collector = AvitoCollector(settings=settings, logger=__import__("logging").getLogger("test"))
        await collector._apply_navigation_delay()

    async def test_dump_html_creates_file(self) -> None:
        debug_dir = Path("data/test_debug_html")
        settings = Settings(debug_dump_dir=debug_dir)
        collector = AvitoCollector(settings=settings, logger=__import__("logging").getLogger("test"))
        target = collector._dump_html("unit_test", "<html>ok</html>")
        self.assertTrue(target.exists())
        self.assertIn("unit_test", target.name)
        target.unlink(missing_ok=True)
        if debug_dir.exists():
            try:
                debug_dir.rmdir()
            except OSError:
                pass


class CliTests(unittest.TestCase):
    def test_positive_int_accepts_valid_values(self) -> None:
        self.assertEqual(positive_int("3"), 3)

    def test_positive_int_rejects_zero_and_non_integer(self) -> None:
        with self.assertRaises(Exception):
            positive_int("0")
        with self.assertRaises(Exception):
            positive_int("abc")

    def test_build_parser_parses_optional_args(self) -> None:
        args = build_parser().parse_args([
            "https://www.avito.ru/moskva/telefony",
            "--pages",
            "2",
            "--detailed",
            "--export",
            "exports/out.csv",
        ])

        self.assertEqual(args.search_url, "https://www.avito.ru/moskva/telefony")
        self.assertEqual(args.pages, 2)
        self.assertTrue(args.detailed)
        self.assertEqual(str(args.export), "exports/out.csv")

    def test_build_paged_url_preserves_existing_query_params(self) -> None:
        url = "https://www.avito.ru/moskva/kvartiry/prodam?cd=1&radius=15"
        paged = AvitoCollector._build_paged_url(url, 3)
        parsed = urlparse(paged)
        query = parse_qs(parsed.query)

        self.assertEqual(parsed.scheme, "https")
        self.assertEqual(query["cd"], ["1"])
        self.assertEqual(query["radius"], ["15"])
        self.assertEqual(query["p"], ["3"])


if __name__ == "__main__":
    unittest.main()
