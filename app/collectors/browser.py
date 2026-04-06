from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from app.utils.config import Settings


@asynccontextmanager
async def create_page(settings: Settings) -> AsyncIterator[tuple[Browser, BrowserContext, Page]]:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=settings.browser_headless)
        context = await browser.new_context(user_agent=settings.user_agent)
        page = await context.new_page()
        page.set_default_timeout(settings.browser_timeout_ms)
        try:
            yield browser, context, page
        finally:
            await context.close()
            await browser.close()
