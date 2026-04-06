from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from app.models.dto import ListingDTO


class AvitoParser:
    base_url = "https://www.avito.ru"

    def parse_catalog(self, html: str) -> list[ListingDTO]:
        soup = BeautifulSoup(html, "html.parser")
        items: list[ListingDTO] = []

        for card in soup.select("[data-marker='item'], [data-marker='catalog-serp'] [itemtype='http://schema.org/Product']"):
            link_tag = card.select_one("a[href]")
            if not link_tag:
                continue

            url = urljoin(self.base_url, link_tag.get("href", ""))
            item_id = self._extract_item_id(card, url)
            if not item_id:
                continue

            title = self._clean_text(
                card.select_one("[itemprop='name'], h3, [data-marker='item-title']")
            ) or link_tag.get_text(strip=True)
            price = self._clean_text(
                card.select_one("[itemprop='price'], meta[itemprop='price'], [data-marker='item-price']")
            )
            location = self._clean_text(card.select_one("[data-marker='item-location'], [class*='geo']"))
            published_at = self._clean_text(card.select_one("[data-marker='item-date'], time"))

            items.append(
                ListingDTO(
                    item_id=item_id,
                    title=title,
                    price=price,
                    url=url,
                    location=location,
                    seller_name=None,
                    published_at=published_at,
                    description=None,
                    scraped_at=datetime.now(timezone.utc),
                )
            )

        return self._deduplicate(items)

    def enrich_listing(self, listing: ListingDTO, html: str) -> ListingDTO:
        soup = BeautifulSoup(html, "html.parser")
        seller_name = self._clean_text(
            soup.select_one("[data-marker='seller-info/name'], [data-marker='seller-link/link'], [class*='seller']")
        )
        description = self._clean_text(
            soup.select_one("[data-marker='item-view/item-description'], [class*='description']")
        )
        published_at = self._clean_text(
            soup.select_one("[data-marker='item-view/item-date'], [data-marker='item-view/item-params'] time, time")
        ) or listing.published_at
        location = self._clean_text(
            soup.select_one("[data-marker='item-view/item-address'], [class*='style-item-address']")
        ) or listing.location
        title = self._clean_text(soup.select_one("h1")) or listing.title
        price = self._clean_text(
            soup.select_one("[data-marker='item-view/item-price'], [itemprop='price'], meta[itemprop='price']")
        ) or listing.price

        return ListingDTO(
            item_id=listing.item_id,
            title=title,
            price=price,
            url=listing.url,
            location=location,
            seller_name=seller_name or listing.seller_name,
            published_at=published_at,
            description=description or listing.description,
            scraped_at=datetime.now(timezone.utc),
        )

    def _extract_item_id(self, card, url: str) -> str | None:
        for attr in ("data-item-id", "data-id"):
            value = card.get(attr)
            if value:
                return str(value)

        match = re.search(r"_(\d+)(?:\?|$)", url)
        if match:
            return match.group(1)

        return None

    @staticmethod
    def _clean_text(node) -> str | None:
        if node is None:
            return None
        if getattr(node, "name", None) == "meta":
            value = node.get("content")
            return value.strip() if value else None
        text = node.get_text(" ", strip=True)
        return re.sub(r"\s+", " ", text).strip() if text else None

    @staticmethod
    def _deduplicate(items: list[ListingDTO]) -> list[ListingDTO]:
        seen: dict[str, ListingDTO] = {}
        for item in items:
            seen[item.item_id] = item
        return list(seen.values())
