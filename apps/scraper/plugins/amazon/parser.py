from __future__ import annotations

import logging
import re
from typing import Any

from bs4 import BeautifulSoup

from apps.scraper.interfaces.base_parser import BaseParser
from apps.scraper.plugins.amazon.selectors import SELECTORS

logger = logging.getLogger(__name__)


class AmazonParser(BaseParser):
    FULL_RESULTS_TEXT_PATTERNS = ("see all results", "عرض كل النتائج")

    def parse_listing_page(self, html: str) -> list[dict]:
        soup = BeautifulSoup(html, "html.parser")
        containers = self._select_containers(soup)
        category_label = self._extract_first(soup, SELECTORS.get("category_label", []))
        products: list[dict] = []

        if not containers:
            products = self._fallback_asin_rows(html)
            if not products:
                logger.warning("zero_products_detected")
            return products

        for container in containers:
            asin = self._extract_asin(container)
            if not asin:
                continue

            raw: dict[str, Any] = {
                "asin": asin,
                "title": self._extract_first(container, SELECTORS.get("title", [])),
                "price_current": self._extract_first(container, SELECTORS.get("price_current", [])),
                "price_original": self._extract_first(container, SELECTORS.get("price_original", [])),
                "image": self._extract_first(container, SELECTORS.get("image", [])),
                "rating": self._extract_first(container, SELECTORS.get("rating", [])),
                "review_count": self._extract_first(container, SELECTORS.get("review_count", [])),
                "brand": self._extract_first(container, SELECTORS.get("brand", [])),
                "source_url": self._normalize_url(
                    self._extract_first(container, SELECTORS.get("source_url", []))
                ),
                "category_label": self._extract_first(container, SELECTORS.get("category_label", []))
                or category_label,
            }
            products.append(raw)

        if not products:
            logger.warning("zero_products_detected")
        return products

    def extract_full_results_url(self, html: str) -> str | None:
        soup = BeautifulSoup(html, "html.parser")
        for link in soup.select("a[href]"):
            href = (link.get("href") or "").strip()
            if not href:
                continue
            text = " ".join(link.get_text(" ", strip=True).split()).lower()
            if any(pattern in text for pattern in self.FULL_RESULTS_TEXT_PATTERNS):
                return self._normalize_url(href)
            if "fs=true" in href and ("ref=lp_" in href or "i=" in href):
                return self._normalize_url(href)
        return None

    def parse_product(self, raw_dict: dict) -> dict:
        # Prioritize Arabic title extraction
        title_ar = self._coalesce(raw_dict, ["title_ar", "title"])
        title_en = self._coalesce(raw_dict, ["title", "title_en"])

        result = {
            "asin": self._coalesce(raw_dict, ["asin", "source_product_id"]),
            "title_ar": title_ar,
            "title_en": title_en,
            "price_current": self._parse_price(self._coalesce(raw_dict, ["price_current", "current_price"])),
            "price_original": self._parse_price(self._coalesce(raw_dict, ["price_original", "original_price"])),
            "image": self._coalesce(raw_dict, ["image", "image_url"]),
            "source_url": self._coalesce(raw_dict, ["source_url", "url"]),
            "category_label": self._coalesce(raw_dict, ["category_label", "source_category_label"]),
            "brand": self._coalesce(raw_dict, ["brand"]),
            "rating": self._parse_float(self._coalesce(raw_dict, ["rating", "rating_value"])),
            "review_count": self._parse_int(self._coalesce(raw_dict, ["review_count"])),
        }
        return result

    @staticmethod
    def _coalesce(raw_dict: dict[str, Any], keys: list[str]) -> Any:
        for key in keys:
            value = raw_dict.get(key)
            if value not in (None, ""):
                return value
        return None

    def _select_containers(self, soup: BeautifulSoup) -> list[Any]:
        for selector in SELECTORS.get("container", []):
            if not selector:
                continue
            matches = soup.select(selector)
            if matches:
                return matches
        return []

    def _extract_asin(self, element: Any) -> str | None:
        for selector in SELECTORS.get("asin", []):
            value = self._extract_first(element, [selector])
            if not value:
                continue
            match = re.search(r"[A-Z0-9]{10}", value)
            if match:
                return match.group(0)
        return None

    def _extract_first(self, element: Any, selectors: list[str]) -> str | None:
        for selector in selectors:
            if not selector:
                continue
            css, mode, attr = self._split_selector(selector)
            if not css:
                continue
            nodes = element.select(css)
            if not nodes:
                continue
            node = nodes[0]
            if mode == "attr":
                value = node.get(attr)
            else:
                value = node.get_text(" ", strip=True)
            if value:
                return " ".join(str(value).split())
        return None

    @staticmethod
    def _split_selector(selector: str) -> tuple[str, str, str | None]:
        if "::attr(" in selector:
            css, attr_part = selector.split("::attr(", 1)
            return css.strip(), "attr", attr_part.rstrip(")")
        if selector.endswith("::text"):
            return selector[: -len("::text")].strip(), "text", None
        return selector.strip(), "text", None

    @staticmethod
    def _normalize_url(url: str | None) -> str | None:
        if not url:
            return None
        if url.startswith("http://") or url.startswith("https://"):
            return url
        if url.startswith("/"):
            return f"https://www.amazon.sa{url}"
        return url

    @staticmethod
    def _fallback_asin_rows(html: str) -> list[dict[str, Any]]:
        products: list[dict[str, Any]] = []
        for asin_match in re.finditer(r"data-asin=[\"\']([A-Z0-9]{10})[\"\']", html):
            asin = asin_match.group(1)
            products.append({"asin": asin})
        return products

    @staticmethod
    def _parse_price(value: Any) -> float | None:
        if value is None:
            return None
        text = str(value)
        text = re.sub(r"[^0-9.,]", "", text).replace(",", "")
        if not text:
            return None
        try:
            return float(text)
        except ValueError:
            return None

    @staticmethod
    def _parse_float(value: Any) -> float | None:
        if value is None:
            return None
        try:
            return float(re.findall(r"\d+(?:\.\d+)?", str(value))[0])
        except Exception:
            return None

    @staticmethod
    def _parse_int(value: Any) -> int | None:
        if value is None:
            return None
        digits = re.sub(r"\D", "", str(value))
        return int(digits) if digits else None


def get_selector_chains() -> dict[str, list[str]]:
    return SELECTORS
