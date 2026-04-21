from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

"""Deprecated Scrapling fetcher.

Superseded by the Scrapy engine under `apps.scraper.engine/`.
Keep this module only for legacy compatibility while the new engine fully replaces it.
"""

try:
    from scrapling.fetchers import StealthyFetcher
except Exception:  # pragma: no cover - handled by runtime error
    StealthyFetcher = None

logger = logging.getLogger(__name__)


class _ResponseAdapter:
    def __init__(self, response: Any) -> None:
        self.raw = response
        self.status = getattr(response, "status", 200)
        body = getattr(response, "body", None)
        text = getattr(response, "text", None)
        if body is not None:
            self.text = str(body)
        elif text is not None:
            self.text = str(text)
        else:
            self.text = ""


@dataclass
class ScraplingFetcher:
    wait_selector: str = "[data-asin]"
    headless: bool = True
    network_idle: bool = False
    timeout_ms: int = 30000

    def fetch(self, url: str, **kwargs: Any):
        if StealthyFetcher is None:
            raise RuntimeError("Scrapling is not available. Install scrapling[all] and run 'scrapling install --force'.")

        headers = {}
        extra_headers = kwargs.get("extra_headers") or {}
        headers.update(extra_headers)
        user_agent = kwargs.get("useragent")
        if user_agent:
            headers.setdefault("User-Agent", user_agent)

        fetcher = StealthyFetcher()
        response = fetcher.fetch(
            url,
            headless=self.headless,
            network_idle=self.network_idle,
            timeout=self.timeout_ms,
            wait_selector=self.wait_selector,
            extra_headers=headers or None,
            google_search=False,
        )
        return _ResponseAdapter(response)
