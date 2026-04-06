from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from app.utils.config import Settings


@asynccontextmanager
async def create_page(settings: Settings) -> AsyncIterator[tuple[Browser, BrowserContext, Page]]:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=settings.browser_headless)
        storage_state = settings.storage_state_path if Path(settings.storage_state_path).exists() else None
        context = await browser.new_context(
            user_agent=settings.user_agent,
            locale="ru-RU",
            timezone_id="Europe/Moscow",
            storage_state=storage_state,
        )
        page = await context.new_page()
        page.set_default_timeout(settings.browser_timeout_ms)
        try:
            yield browser, context, page
        finally:
            settings.storage_state_path.parent.mkdir(parents=True, exist_ok=True)
            await context.storage_state(path=str(settings.storage_state_path))
            await context.close()
            await browser.close()
