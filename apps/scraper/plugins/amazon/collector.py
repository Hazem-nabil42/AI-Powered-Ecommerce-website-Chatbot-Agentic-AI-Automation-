from __future__ import annotations

import hashlib
import logging
from time import perf_counter
from typing import Generator
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from apps.core.constants import CATEGORY_SEED_URLS, CATEGORY_SLUGS
from apps.core.exceptions import BlockDetectedError
from apps.core.exceptions import CollectionError
from apps.scraper.interfaces.base_collector import BaseCollector
from apps.scraper.models import IngestionRun, ScraperLog
from apps.scraper.plugins.amazon.parser import AmazonParser
from apps.scraper.stealth.block_detector import BlockDetector
from apps.scraper.stealth.pacing import DelayManager
from apps.scraper.stealth.tls_fingerprint import TLSProfileManager
from apps.scraper.stealth.user_agent_policy import UserAgentPolicy

logger = logging.getLogger(__name__)


class AmazonCollector(BaseCollector):
    def __init__(self, fetcher: object | None = None, run: IngestionRun | None = None) -> None:
        self.fetcher = fetcher
        self.run = run
        self.delay_manager = DelayManager()
        self.ua_policy = UserAgentPolicy()
        self.tls_manager = TLSProfileManager()
        self.block_detector = BlockDetector()
        self.parser = AmazonParser()

    def collect_category(self, category_slug: str, max_pages: int = 5) -> Generator[dict, None, None]:
        if not self.fetcher:
            raise CollectionError("AmazonCollector requires a fetcher instance")
        if category_slug not in CATEGORY_SEED_URLS:
            raise CollectionError(f"Unknown category slug: {category_slug}")

        seed_url = CATEGORY_SEED_URLS[category_slug]
        slug_to_label = {slug: arabic for arabic, slug in CATEGORY_SLUGS.items()}
        pages = max(1, min(max_pages, 5))

        landing_response, landing_latency_ms, _, landing_tls_profile = self._fetch_page(seed_url)
        landing_status = getattr(landing_response, "status", 200)
        landing_text = getattr(landing_response, "text", "")
        try:
            self.block_detector.ensure_not_blocked(landing_status, landing_text, seed_url)
            self._log_scraper_request(
                status=ScraperLog.STATUS_SUCCESS,
                url=seed_url,
                status_code=landing_status,
                latency_ms=landing_latency_ms,
                tls_profile=landing_tls_profile,
            )
        except BlockDetectedError as exc:
            self._log_scraper_request(
                status=ScraperLog.STATUS_BLOCKED,
                url=seed_url,
                status_code=landing_status,
                latency_ms=landing_latency_ms,
                tls_profile=landing_tls_profile,
                error_message=str(exc),
            )
            raise

        full_results_url = self.parser.extract_full_results_url(landing_text)
        base_listing_url = full_results_url or seed_url

        for page_num in range(1, pages + 1):
            url = self._with_page(base_listing_url, page_num)
            response, latency_ms, request_profile, tls_profile = self._fetch_page(url)

            status_code = getattr(response, "status", 200)
            text = getattr(response, "text", "")
            try:
                self.block_detector.ensure_not_blocked(status_code, text, url)
                self._log_scraper_request(
                    status=ScraperLog.STATUS_SUCCESS,
                    url=url,
                    status_code=status_code,
                    latency_ms=latency_ms,
                    tls_profile=tls_profile,
                )
            except BlockDetectedError as exc:
                self._log_scraper_request(
                    status=ScraperLog.STATUS_BLOCKED,
                    url=url,
                    status_code=status_code,
                    latency_ms=latency_ms,
                    tls_profile=tls_profile,
                    error_message=str(exc),
                )
                raise

            rows = self.parser.parse_listing_page(text)
            if not rows:
                logger.warning("page_no_products", extra={"url": url, "page": page_num})
            for row in rows:
                row = self.parser.parse_product(row)
                row["source_url"] = row.get("source_url") or url
                label = (row.get("category_label") or "").strip()
                if not label or label in {"القسم", "Departments"}:
                    row["category_label"] = slug_to_label.get(category_slug, "إلكترونيات")
                else:
                    row["category_label"] = label
                row["latency_ms"] = latency_ms
                row["tls_profile"] = tls_profile
                row["user_agent_hash"] = hashlib.sha256(request_profile["user_agent"].encode("utf-8")).hexdigest()
                yield row

    def _fetch_page(self, url: str) -> tuple[object, int, dict, str]:
        self.delay_manager.wait()
        request_profile = self.ua_policy.rotate()
        tls_profile = self.tls_manager.get_current_profile()
        started = perf_counter()
        try:
            response = self.fetcher.fetch(url, useragent=request_profile["user_agent"], extra_headers=request_profile["headers"])
            latency_ms = int((perf_counter() - started) * 1000)
            return response, latency_ms, request_profile, tls_profile
        except Exception as exc:
            latency_ms = int((perf_counter() - started) * 1000)
            self._log_scraper_request(
                status=ScraperLog.STATUS_FAILED,
                url=url,
                latency_ms=latency_ms,
                tls_profile=tls_profile,
                error_message=str(exc),
            )
            raise

    def _log_scraper_request(
        self,
        *,
        status: str,
        url: str,
        status_code: int | None = None,
        latency_ms: int | None = None,
        tls_profile: str | None = None,
        error_message: str | None = None,
    ) -> None:
        if not self.run:
            return
        try:
            ScraperLog.objects.create(
                run=self.run,
                platform="amazon",
                task_name="collect_category",
                status=status,
                url=url,
                status_code=status_code,
                latency_ms=latency_ms,
                tls_profile=tls_profile,
                error_message=error_message,
            )
        except Exception as exc:
            logger.warning("scraper_log_emit_failed", extra={"error": str(exc), "url": url})

    @staticmethod
    def _with_page(url: str, page_num: int) -> str:
        parts = urlsplit(url)
        query = dict(parse_qsl(parts.query, keep_blank_values=True))
        query["page"] = str(page_num)
        new_query = urlencode(query)
        return urlunsplit((parts.scheme, parts.netloc, parts.path, new_query, parts.fragment))
