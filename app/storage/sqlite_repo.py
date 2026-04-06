from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from app.models.dto import ListingDTO


class SQLiteRepository:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.database_path)
        self.connection.row_factory = sqlite3.Row

    def create_schema(self) -> None:
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS listings (
                item_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                price TEXT,
                url TEXT NOT NULL,
                location TEXT,
                seller_name TEXT,
                published_at TEXT,
                description TEXT,
                scraped_at TEXT NOT NULL
            )
            """
        )
        self.connection.commit()

    def upsert_many(self, listings: list[ListingDTO]) -> None:
        self.connection.executemany(
            """
            INSERT INTO listings (
                item_id, title, price, url, location, seller_name, published_at, description, scraped_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(item_id) DO UPDATE SET
                title = excluded.title,
                price = excluded.price,
                url = excluded.url,
                location = excluded.location,
                seller_name = excluded.seller_name,
                published_at = excluded.published_at,
                description = excluded.description,
                scraped_at = excluded.scraped_at
            """,
            [
                (
                    item.item_id,
                    item.title,
                    item.price,
                    item.url,
                    item.location,
                    item.seller_name,
                    item.published_at,
                    item.description,
                    item.scraped_at.isoformat(),
                )
                for item in listings
            ],
        )
        self.connection.commit()

    def export_to_csv(self, target_path: Path) -> Path:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        rows = self.connection.execute("SELECT * FROM listings ORDER BY scraped_at DESC").fetchall()

        with target_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "item_id",
                    "title",
                    "price",
                    "url",
                    "location",
                    "seller_name",
                    "published_at",
                    "description",
                    "scraped_at",
                ],
            )
            writer.writeheader()
            writer.writerows(dict(row) for row in rows)

        return target_path

    def close(self) -> None:
        self.connection.close()
