from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote_plus

from apps.core.constants import CURRENCY_SAR, HALALA_FACTOR
from apps.core.exceptions import NormalizationError
from apps.scraper.orchestration.taxonomy_mapper import TaxonomyMapper
from apps.scraper.services.translation import get_translation_service


logger = logging.getLogger(__name__)


class ProductNormalizer:
    PARSER_VERSION = "amazon_parser_v1.0.0"
    NOON_PARSER_VERSION = "noon_parser_v1.0.0"

    def __init__(self, mapper: TaxonomyMapper | None = None) -> None:
        self.mapper = mapper or TaxonomyMapper()
        self.translation_service = get_translation_service()

    def normalize(self, raw_product: dict[str, Any]) -> dict[str, Any]:
        if raw_product.get("platform") == "noon" or raw_product.get("source_category_slug"):
            return self._normalize_noon(raw_product)

        source_category_label = raw_product.get("category_label") or ""
        mapped = self.mapper.map_category(source_category_label)
        if not mapped:
            return self._build_soft_reject(raw_product, "unknown_category", "Source category could not be mapped")

        mapped_category, confidence = mapped
        current = self._to_halala(raw_product.get("price_current"))
        original = self._to_halala(raw_product.get("price_original"))
        if current is None:
            raise NormalizationError("price_current is required")

        discount, normalized_original = self._classify_deal(current, original)
        title_ar = self._ensure_arabic_title(
            raw_product.get("title_ar"),
            raw_product.get("title")
        )
        payload = {
            "platform": "amazon",
            "source_product_id": raw_product.get("asin") or raw_product.get("source_product_id"),
            "source_url": raw_product.get("source_url"),
            "source_category_label": source_category_label,
            "mapped_static_category": mapped_category,
            "title_ar": title_ar,
            "title_en": raw_product.get("title") or raw_product.get("title_en"),
            "description_ar": None,
            "brand": raw_product.get("brand"),
            "currency": CURRENCY_SAR,
            "price_current": current,
            "price_original": normalized_original,
            "discount_percentage": discount,
            "deal_expires_at": None,
            "rating_value": raw_product.get("rating"),
            "rating_count": raw_product.get("review_count"),
            "image_url": raw_product.get("image"),
            "image_alt_text": None,
            "gallery_urls": [{"url": raw_product.get("image"), "alt_text": None, "sort_order": 0}] if raw_product.get("image") else [],
            "slug": None,
            "extraction_meta": {
                "scraped_at": datetime.now(timezone.utc).isoformat(),
                "parser_version": self.PARSER_VERSION,
                "tls_profile": raw_product.get("tls_profile", "chromium-headless"),
                "user_agent_hash": raw_product.get("user_agent_hash", ""),
                "source_latency_ms": int(raw_product.get("latency_ms", 0)),
                "confidence_score": confidence,
            },
        }
        soft_reason = self._check_business_rules(payload)
        if soft_reason:
            payload["_soft_reject"] = {
                "reason_code": "suspicious_economics",
                "reason_detail": soft_reason,
            }
        return payload

    def _ensure_arabic_title(self, title_ar: str | None, title_en: str | None) -> str:
        """Ensure we have an Arabic title, translating from English if needed"""
        if title_ar and title_ar.strip():
            return title_ar

        if not title_en or not title_en.strip():
            return ""

        # Try to translate English title to Arabic
        translated = self.translation_service.translate_to_arabic(title_en)
        if translated:
            return translated

        # Fallback to English if translation fails
        logger.warning(f"Failed to translate English title, using fallback: {title_en[:50]}")
        return title_en

    def _normalize_noon(self, raw_product: dict[str, Any]) -> dict[str, Any]:
        source_category_label = raw_product.get("source_category_slug") or raw_product.get("category_label") or ""
        mapped = self.mapper.map_category(source_category_label)
        if not mapped:
            return self._build_soft_reject(raw_product, "unknown_category", "Source category could not be mapped", platform="noon")

        mapped_category, confidence = mapped
        current = self._to_halala(raw_product.get("price_current_sar"))
        original = self._to_halala(raw_product.get("price_original_sar"))
        if current is None:
            raise NormalizationError("price_current is required")

        discount, normalized_original = self._classify_deal(current, original)
        image_urls = raw_product.get("image_urls") or []
        gallery_urls = [{"url": url, "alt_text": None, "sort_order": index} for index, url in enumerate(image_urls)]
        hero_image = image_urls[0] if image_urls else ""
        source_url = raw_product.get("source_url") or ""
        title_ar = self._ensure_arabic_title(
            raw_product.get("title_ar"),
            raw_product.get("title_en")
        )
        return {
            "platform": "noon",
            "source_product_id": raw_product.get("source_product_id"),
            "source_url": source_url,
            "affiliate_url": self._build_noon_affiliate_url(source_url),
            "source_category_label": source_category_label,
            "mapped_static_category": mapped_category,
            "title_ar": title_ar,
            "title_en": raw_product.get("title_en") or raw_product.get("title_ar"),
            "description_ar": None,
            "brand": raw_product.get("brand"),
            "currency": CURRENCY_SAR,
            "price_current": current,
            "price_original": normalized_original,
            "discount_percentage": discount,
            "deal_expires_at": None,
            "rating_value": raw_product.get("rating_value"),
            "rating_count": raw_product.get("rating_count"),
            "image_url": hero_image,
            "image_alt_text": None,
            "gallery_urls": gallery_urls,
            "slug": None,
            "extraction_meta": {
                "scraped_at": datetime.now(timezone.utc).isoformat(),
                "parser_version": self.NOON_PARSER_VERSION,
                "tls_profile": raw_product.get("tls_profile", "patchright-chromium"),
                "user_agent_hash": raw_product.get("user_agent_hash", ""),
                "source_latency_ms": int(raw_product.get("latency_ms", 0)),
                "confidence_score": confidence,
            },
        }

    @staticmethod
    def _to_halala(value: Any) -> int | None:
        if value in (None, ""):
            return None
        try:
            return int(round(float(value) * HALALA_FACTOR))
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _classify_deal(current: int, original: int | None) -> tuple[int, int | None]:
        if original is None or original <= current:
            return 0, None

        raw_discount = ((original - current) / original) * 100
        discount = int(round(raw_discount))
        if discount < 1:
            discount = 1
        if discount > 100:
            discount = 100
        return discount, original

    @staticmethod
    def _check_business_rules(payload: dict[str, Any]) -> str | None:
        current = payload.get("price_current")
        original = payload.get("price_original")
        discount = payload.get("discount_percentage", 0)
        if discount > 90:
            return "discount_gt_90"
        if original and original <= current and discount > 0:
            return "discount_inconsistent"
        return None

    @staticmethod
    def _build_soft_reject(raw_product: dict[str, Any], code: str, detail: str, platform: str = "amazon") -> dict[str, Any]:
        if platform == "noon":
            image_urls = raw_product.get("image_urls") or []
            product_id = raw_product.get("source_product_id") or ""
            title = raw_product.get("title_ar") or raw_product.get("title_en") or ""
            category_label = raw_product.get("source_category_slug") or raw_product.get("category_label") or ""
            image_url = image_urls[0] if image_urls else ""
            parser_version = ProductNormalizer.NOON_PARSER_VERSION
            tls_profile = raw_product.get("tls_profile", "patchright-chromium")
        else:
            product_id = raw_product.get("asin") or raw_product.get("source_product_id") or ""
            title = raw_product.get("title") or raw_product.get("title_ar") or ""
            category_label = raw_product.get("category_label") or ""
            image_url = raw_product.get("image") or ""
            parser_version = ProductNormalizer.PARSER_VERSION
            tls_profile = raw_product.get("tls_profile", "chromium-headless")

        return {
            "platform": platform,
            "source_product_id": product_id,
            "source_url": raw_product.get("source_url") or "",
            "affiliate_url": raw_product.get("affiliate_url") or raw_product.get("source_url") or "",
            "source_category_label": category_label,
            "mapped_static_category": "منوعات",
            "title_ar": title,
            "currency": CURRENCY_SAR,
            "price_current": 0,
            "discount_percentage": 0,
            "deal_expires_at": None,
            "image_url": image_url,
            "gallery_urls": [],
            "extraction_meta": {
                "scraped_at": datetime.now(timezone.utc).isoformat(),
                "parser_version": parser_version,
                "tls_profile": tls_profile,
                "user_agent_hash": raw_product.get("user_agent_hash", ""),
                "source_latency_ms": int(raw_product.get("latency_ms", 0)),
            },
            "_soft_reject": {"reason_code": code, "reason_detail": detail},
            # Preserved raw fields for lossless rescue (noon only).
            # The rescue_noon_reviews command reads these to rebuild a full
            # normalised payload without re-scraping.
            **({"_raw_noon_fields": {
                "price_current_sar": raw_product.get("price_current_sar"),
                "price_original_sar": raw_product.get("price_original_sar"),
                "brand": raw_product.get("brand"),
                "rating_value": raw_product.get("rating_value"),
                "rating_count": raw_product.get("rating_count"),
                "image_urls": raw_product.get("image_urls") or [],
                "title_ar": raw_product.get("title_ar"),
                "title_en": raw_product.get("title_en"),
            }} if platform == "noon" else {}),
        }

    @staticmethod
    def _build_noon_affiliate_url(source_url: str | None) -> str:
        if not source_url:
            return ""

        template = os.environ.get("NOON_AFFILIATE_TEMPLATE", "").strip()
        if not template:
            return source_url
        if "{url}" not in template:
            logger.warning("NOON_AFFILIATE_TEMPLATE is missing '{url}' placeholder; falling back to source URL")
            return source_url
        return template.replace("{url}", quote_plus(source_url))
