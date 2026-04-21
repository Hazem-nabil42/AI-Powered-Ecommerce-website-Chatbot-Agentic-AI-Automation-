from __future__ import annotations

import asyncio
import logging
import random
from typing import Any, Generator
from urllib.parse import urlencode

from asgiref.sync import sync_to_async
from apps.core.exceptions import BlockDetectedError, CollectionError
from apps.scraper.interfaces.base_collector import BaseCollector
from apps.scraper.models import IngestionRun, ReviewQueue, ScraperLog

from .browser import build_context_options, launch_browser
from .category_map import NOON_CATEGORY_MAP
from .parser import NoonParser
from .stealth import MicroBreakTracker, NoonDelayManager


logger = logging.getLogger(__name__)

_SUBCATEGORY_DISCOVERY_JS = """(currentSlug) => {
    const selectors = [
        'nav a[href*="/saudi-ar/"]',
        '[role="navigation"] a[href*="/saudi-ar/"]',
        '[data-qa*="category"] a[href*="/saudi-ar/"]',
        '[data-testid*="category"] a[href*="/saudi-ar/"]',
        'aside a[href*="/saudi-ar/"]'
    ];
    const current = currentSlug.replace(/\\/$/, '');
    const seen = new Set();
    for (const selector of selectors) {
        for (const link of document.querySelectorAll(selector)) {
            const href = link.getAttribute('href') || '';
            if (!href.includes('/saudi-ar/') || href.includes('/p/')) {
                continue;
            }
            const path = href.split('/saudi-ar/')[1].split('?')[0].replace(/\\/$/, '');
            if (!path || path === current) {
                continue;
            }
            const segments = path.split('/').filter(Boolean);
            if (segments.length < 2) {
                continue;
            }
            seen.add(path);
        }
    }
    return Array.from(seen);
}"""


class NoonCollector(BaseCollector):
    _clean_cycle_count = 0

    @classmethod
    def reset_clean_cycle_count(cls) -> None:
        cls._clean_cycle_count = 0

    def __init__(self, run: IngestionRun | None = None, parser: NoonParser | None = None) -> None:
        self.run = run
        self.parser = parser or NoonParser()
        self.delay_manager = NoonDelayManager()
        self.micro_break = MicroBreakTracker(recycle_every=200)

    def collect_category(self, category_slug: str, max_pages: int = 50) -> Generator[dict, None, None]:
        if category_slug not in NOON_CATEGORY_MAP:
            self._push_review("CATEGORY_MAP_FAIL", {"category_slug": category_slug})
            raise CollectionError(f"Unknown Noon category slug: {category_slug}")

        logger.info("Noon clean_cycle_count=%d", self.__class__._clean_cycle_count)
        adaptive_cap = 20 if self.__class__._clean_cycle_count >= 3 else 5
        page_limit = max(1, min(max_pages, adaptive_cap, 50))
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        session_open = False
        playwright = None
        browser = None
        page = None

        try:
            playwright, browser, page, subcategories = loop.run_until_complete(self._open_collection_session(category_slug))
            session_open = True
            for index, subcategory in enumerate(subcategories):
                page_number = 1
                while page_number <= page_limit:
                    parsed_products, page, should_continue = loop.run_until_complete(
                        self._collect_page(browser, page, category_slug, subcategory, page_number)
                    )
                    for product in parsed_products:
                        yield product
                    if not should_continue:
                        break
                    page_number += 1

                if index < len(subcategories) - 1:
                    loop.run_until_complete(self.delay_manager.sleep_between_categories())
        except BlockDetectedError:
            self.reset_clean_cycle_count()
            raise
        else:
            previous_count = self.__class__._clean_cycle_count
            self.__class__._clean_cycle_count += 1
            logger.info("Noon clean_cycle_count transition %d->%d", previous_count, self.__class__._clean_cycle_count)
        finally:
            if session_open:
                loop.run_until_complete(self._close_collection_session(playwright, browser, page))
            asyncio.set_event_loop(None)
            loop.close()

    async def _open_collection_session(self, category_slug: str):
        playwright, browser = await launch_browser()
        context = await browser.new_context(**build_context_options())
        page = await context.new_page()
        subcategories = await self._discover_subcategories(page, category_slug)
        return playwright, browser, page, subcategories

    async def _close_collection_session(self, playwright, browser, page) -> None:
        await page.context.close()
        await browser.close()
        await playwright.stop()

    async def _discover_subcategories(self, page, category_slug: str) -> list[str]:
        response = await page.goto(f"https://www.noon.com/saudi-ar/{category_slug}/", wait_until="domcontentloaded", timeout=30000)
        if response is not None and getattr(response, "status", None) == 403:
            raise BlockDetectedError("Noon block: HTTP 403")
        await self._apply_human_telemetry(page)
        html = await page.content()
        self._ensure_not_blocked(html)

        subcategories = await page.evaluate(_SUBCATEGORY_DISCOVERY_JS, category_slug)
        if not subcategories:
            return [category_slug]
        return sorted(subcategories)[:20]

    async def _collect_page(self, browser, page, category_slug: str, subcategory: str, page_number: int) -> tuple[list[dict[str, Any]], Any, bool]:
        parsed_products: list[dict[str, Any]] = []
        response = await page.goto(self._build_listing_url(subcategory, page_number), wait_until="domcontentloaded", timeout=30000)
        if response is not None and getattr(response, "status", None) == 403:
            raise BlockDetectedError("Noon block: HTTP 403")
        await self._apply_human_telemetry(page)
        html = await page.content()
        self._ensure_not_blocked(html)
        raw_products = self.parser.parse_listing_page(html)
        if not raw_products:
            await sync_to_async(self._push_review, thread_sensitive=False)("SCHEMA_DRIFT", {"category_slug": category_slug, "subcategory": subcategory, "page": page_number})
            return parsed_products, page, False

        for raw_product in raw_products:
            raw_product["source_category_slug"] = category_slug
            raw_product["source_subcategory"] = subcategory
            parsed = self.parser.parse_product(raw_product)
            if parsed:
                parsed_products.append(parsed)

        self.micro_break.record_page()
        await self.micro_break.maybe_take_micro_break()
        await self.delay_manager.sleep_between_pages()
        if self.micro_break.should_recycle_context():
            logger.info("Noon context recycle threshold reached after %d pages", self.micro_break.pages_since_recycle)
            page = await self._recycle_page(browser, page)
            self.micro_break.reset_after_recycle()

        return parsed_products, page, True

    async def _recycle_page(self, browser, page):
        await page.context.close()
        context = await browser.new_context(**build_context_options())
        return await context.new_page()

    async def _apply_human_telemetry(self, page) -> None:
        await self._move_mouse(page)
        await self._incremental_scroll(page)
        await asyncio.sleep(random.uniform(0.1, 0.35))

    async def _move_mouse(self, page) -> None:
        try:
            await page.mouse.move(random.randint(80, 260), random.randint(120, 340), steps=random.randint(8, 20))
        except Exception:
            logger.debug("Failed Noon mouse movement telemetry", exc_info=True)

    async def _incremental_scroll(self, page) -> None:
        try:
            for _ in range(random.randint(1, 2)):
                await page.mouse.wheel(0, random.randint(240, 520))
                await asyncio.sleep(random.uniform(0.05, 0.2))
        except Exception:
            logger.debug("Failed Noon incremental scroll telemetry", exc_info=True)

    @staticmethod
    def _build_listing_url(category_path: str, page_number: int) -> str:
        query = urlencode({"sort[by]": "popularity", "sort[dir]": "desc", "limit": "50", "page": str(page_number)})
        return f"https://www.noon.com/saudi-ar/{category_path.strip('/')}/?{query}"

    @staticmethod
    def _ensure_not_blocked(html: str) -> None:
        lowered = html.lower()
        if any(marker in lowered for marker in ["access denied", "captcha", "pardon our interruption"]):
            raise BlockDetectedError("Noon block detected")

    def _push_review(self, reason_code: str, payload: dict[str, Any]) -> None:
        if not self.run:
            return
        ReviewQueue.objects.create(
            run=self.run,
            platform="noon",
            source_product_id=payload.get("source_product_id"),
            reason_code=reason_code,
            reason_detail=reason_code,
            payload_json=payload,
        )
        try:
            ScraperLog.objects.create(
                run=self.run,
                platform="noon",
                task_name="collect_category",
                status=ScraperLog.STATUS_FAILED if reason_code != "SCHEMA_DRIFT" else ScraperLog.STATUS_RETRY,
                error_message=reason_code,
            )
        except Exception:
            logger.debug("Failed to emit Noon ScraperLog", exc_info=True)