from __future__ import annotations

import asyncio
import random

import scrapy

from .behavioral import get_category_delay, get_page_delay
from .config import (
    BACKOFF_BASE_DELAY,
    BACKOFF_JITTER,
    BACKOFF_MAX_DELAY,
    BACKOFF_MULTIPLIER,
    BASE_SEARCH_URL,
    CATEGORIES,
    CONSECUTIVE_503_SKIP,
    LANGUAGE_PARAM,
    PAGES_PER_CATEGORY,
)
from .extractors import extract_products, has_next_page
from .items import ProductItem
from .logger_setup import get_logger


logger = get_logger(__name__)


class AmazonSaSpider(scrapy.Spider):
    name = "amazon_sa"
    handle_httpstatus_list = [503]
    custom_settings = {"DOWNLOAD_DELAY": 0}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._consecutive_503: dict[str, int] = {}

    async def start(self):
        for index, category in enumerate(CATEGORIES):
            slug = category["slug"]
            url = f"{BASE_SEARCH_URL}?{category['params']}&{LANGUAGE_PARAM}&page=1"

            if index > 0:
                delay = get_category_delay()
                logger.info("Waiting %.1f s before starting category '%s'", delay, slug)
                await asyncio.sleep(delay)

            self._consecutive_503[slug] = 0
            logger.info("Starting category: %s (page 1)", slug)
            yield scrapy.Request(
                url=url,
                callback=self.parse_listing,
                cb_kwargs={"category": category, "page": 1},
                dont_filter=True,
            )

    async def parse_listing(self, response, category: dict[str, str], page: int):
        slug = category["slug"]
        if response.status == 503:
            async for request in self._handle_503(category, page):
                yield request
            return

        self._consecutive_503[slug] = 0

        count = 0
        for product_data in extract_products(response, slug, page):
            count += 1
            yield ProductItem(
                **product_data,
                category_slug=slug,
                category_name_ar=category["name_ar"],
            )

        logger.info("%s page %d - %d products extracted", slug, page, count)
        if count == 0:
            logger.warning("0 products on %s page %d - possible layout change or soft block", slug, page)

        next_page = page + 1
        if has_next_page(response) and next_page <= PAGES_PER_CATEGORY:
            delay = get_page_delay()
            logger.info("Waiting %.1f s before %s page %d", delay, slug, next_page)
            await asyncio.sleep(delay)
            next_url = f"{BASE_SEARCH_URL}?{category['params']}&{LANGUAGE_PARAM}&page={next_page}"
            yield scrapy.Request(
                url=next_url,
                callback=self.parse_listing,
                cb_kwargs={"category": category, "page": next_page},
                dont_filter=True,
            )
        else:
            logger.info("Finished category '%s' after %d pages", slug, page)

    async def _handle_503(self, category: dict[str, str], page: int):
        slug = category["slug"]
        self._consecutive_503[slug] = self._consecutive_503.get(slug, 0) + 1
        streak = self._consecutive_503[slug]

        if streak >= CONSECUTIVE_503_SKIP:
            logger.warning("Skipping '%s' after %d consecutive 503 responses", slug, streak)
            return

        raw_delay = min(BACKOFF_BASE_DELAY * (BACKOFF_MULTIPLIER ** (streak - 1)), BACKOFF_MAX_DELAY)
        jitter = raw_delay * BACKOFF_JITTER * (2 * random.random() - 1)
        delay = max(raw_delay + jitter, BACKOFF_BASE_DELAY)

        logger.warning("503 on %s page %d (streak %d) - backing off %.0f s", slug, page, streak, delay)
        await asyncio.sleep(delay)

        retry_url = f"{BASE_SEARCH_URL}?{category['params']}&{LANGUAGE_PARAM}&page={page}"
        yield scrapy.Request(
            url=retry_url,
            callback=self.parse_listing,
            cb_kwargs={"category": category, "page": page},
            dont_filter=True,
        )