from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass(slots=True)
class ListingDTO:
    item_id: str
    title: str
    price: Optional[str]
    url: str
    location: Optional[str]
    seller_name: Optional[str]
    published_at: Optional[str]
    description: Optional[str]
    scraped_at: datetime
