from __future__ import annotations

import json
import logging
import re
from typing import Any

from apps.scraper.interfaces.base_parser import BaseParser


logger = logging.getLogger(__name__)

_SCRIPT_RE = re.compile(r"<script[^>]*>(.*?)</script>", re.DOTALL | re.IGNORECASE)
_HITS_MARKER = '\\"hits\\":['
_NOON_BASE_URL = "https://www.noon.com"
_CDN_BASE = "https://f.nooncdn.com/p/"
_CDN_SUFFIX = ".jpg"


class NoonParser(BaseParser):
    def parse_listing_page(self, html: str) -> list[dict]:
        payload = "".join(self._extract_flight_scripts(html))
        if not payload:
            logger.warning("SCHEMA_DRIFT: no self.__next_f.push payloads found")
            return []

        marker_idx = payload.find(_HITS_MARKER)
        if marker_idx == -1:
            logger.warning("SCHEMA_DRIFT: no hits marker found in Noon payload")
            return []

        arr_start = marker_idx + len(_HITS_MARKER) - 1
        arr_end = self._find_matching_bracket(payload, arr_start)
        if arr_end == -1:
            logger.warning("Noon payload bracket counting failed")
            return []

        raw_hits = payload[arr_start + 1 : arr_end]
        unescaped = (
            raw_hits
            .replace('\\"', '"')
            .replace("\\\\/", "/")
            .replace("\\\\\\\\", "\\")
        )
        if not unescaped.strip():
            return []

        try:
            data = json.loads("[" + unescaped + "]")
        except json.JSONDecodeError:
            logger.warning("Noon payload JSON decode failed; falling back to object parsing")
            data = self._extract_product_objects(unescaped)
        return [self._decode_escaped_strings(row) for row in data if isinstance(row, dict)]

    def parse_product(self, raw_dict: dict) -> dict | None:
        sku = self._coalesce(raw_dict, ["sku"])
        title_ar = self._coalesce(raw_dict, ["name"])
        title_en = self._coalesce(raw_dict, ["name_en"]) or title_ar
        title_ar = title_ar or title_en
        price_original = self._to_float(raw_dict.get("price"))
        price_current = self._to_float(raw_dict.get("sale_price")) or price_original
        source_url = self._normalize_url(raw_dict.get("url"))
        if not sku or not title_ar or price_original is None or price_original <= 0 or not source_url:
            return None

        image_keys = raw_dict.get("image_keys") or []
        image_urls = [self._build_image_url(key) for key in image_keys if key]
        rating_data = raw_dict.get("product_rating") or {}
        return {
            "platform": "noon",
            "source_product_id": sku,
            "title_ar": title_ar,
            "title_en": title_en,
            "brand": self._coalesce(raw_dict, ["brand_code", "brand"]),
            "price_original_sar": price_original,
            "price_current_sar": price_current,
            "image_urls": image_urls,
            "source_url": source_url,
            "stock_available": bool(raw_dict.get("is_buyable", True)),
            "source_category_slug": raw_dict.get("source_category_slug"),
            "source_subcategory": raw_dict.get("source_subcategory"),
            "rating_value": self._to_float(rating_data.get("value") or raw_dict.get("rating_value")),
            "rating_count": self._to_int(rating_data.get("count") or raw_dict.get("rating_count")),
        }

    @staticmethod
    def _extract_flight_scripts(html: str) -> list[str]:
        scripts: list[str] = []
        for match in _SCRIPT_RE.finditer(html):
            text = match.group(1)
            if "self.__next_f.push" in text:
                scripts.append(text)
        return scripts

    @staticmethod
    def _find_matching_bracket(payload: str, start_index: int) -> int:
        depth = 0
        for index in range(start_index, len(payload)):
            char = payload[index]
            if char == "[":
                depth += 1
            elif char == "]":
                depth -= 1
                if depth == 0:
                    return index
        return -1

    @staticmethod
    def _extract_product_objects(hits_body: str) -> list[dict[str, Any]]:
        products: list[dict[str, Any]] = []
        cursor = 0
        while cursor < len(hits_body):
            start = hits_body.find("{", cursor)
            if start == -1:
                break

            depth = 0
            end = -1
            for index in range(start, len(hits_body)):
                char = hits_body[index]
                if char == "{":
                    depth += 1
                elif char == "}":
                    depth -= 1
                    if depth == 0:
                        end = index + 1
                        break

            if end == -1:
                break

            try:
                parsed = json.loads(hits_body[start:end])
            except json.JSONDecodeError:
                logger.debug("Skipping malformed Noon object at offset %d", start)
            else:
                if isinstance(parsed, dict):
                    products.append(parsed)
            cursor = end
        return products

    @classmethod
    def _decode_escaped_strings(cls, value: Any) -> Any:
        if isinstance(value, dict):
            return {key: cls._decode_escaped_strings(item) for key, item in value.items()}
        if isinstance(value, list):
            return [cls._decode_escaped_strings(item) for item in value]
        if isinstance(value, str):
            return (
                value
                .replace("\\n", "\n")
                .replace("\\t", "\t")
                .replace("\\r", "\r")
                .replace("\\/", "/")
                .replace('\\"', '"')
                .replace("\\\\", "\\")
            )
        return value

    @staticmethod
    def _build_image_url(image_key: str) -> str:
        return f"{_CDN_BASE}{image_key}{_CDN_SUFFIX}"

    @staticmethod
    def _normalize_url(url: str | None) -> str | None:
        if not url:
            return None
        if url.startswith("http://") or url.startswith("https://"):
            return url
        if url.startswith("/"):
            return f"{_NOON_BASE_URL}{url}"
        return f"{_NOON_BASE_URL}/{url.lstrip('/')}"

    @staticmethod
    def _coalesce(raw_dict: dict[str, Any], keys: list[str]) -> Any:
        for key in keys:
            value = raw_dict.get(key)
            if value not in (None, ""):
                return value
        return None

    @staticmethod
    def _to_float(value: Any) -> float | None:
        if value in (None, ""):
            return None
        return float(value)

    @staticmethod
    def _to_int(value: Any) -> int | None:
        if value in (None, ""):
            return None
        return int(value)