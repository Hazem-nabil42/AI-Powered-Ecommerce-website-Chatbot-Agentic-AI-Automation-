from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from asgiref.sync import sync_to_async
from django.db import transaction
from django.utils import timezone

from apps.core.constants import HALALA_FACTOR
from apps.core.models import Category, PriceHistory, Product
from apps.scraper.models import IngestionRun, IngestionRunItem, ReviewQueue

from .config import CATEGORY_SLUG_MAP
from .logger_setup import get_logger


logger = get_logger(__name__)


@dataclass
class PipelineStats:
    processed: int = 0
    created: int = 0
    updated: int = 0
    skipped: int = 0
    failed: int = 0

    def as_dict(self) -> dict[str, int]:
        return {
            "processed": self.processed,
            "created": self.created,
            "updated": self.updated,
            "skipped": self.skipped,
            "failed": self.failed,
        }


class DjangoORMPipeline:
    def __init__(self) -> None:
        self.run: IngestionRun | None = None
        self.stats = PipelineStats()
        self.categories_by_slug: dict[str, Category] = {}
        self.categories_by_name: dict[str, Category] = {}

    async def open_spider(self, spider) -> None:
        await sync_to_async(self._sync_open_spider, thread_sensitive=False)(spider)

    def _sync_open_spider(self, spider) -> None:
        self.categories_by_slug = {category.slug: category for category in Category.objects.filter(is_active=True)}
        self.categories_by_name = {category.name_ar: category for category in self.categories_by_slug.values()}
        self.run = IngestionRun.objects.create(source="amazon", category_slug="all", status=IngestionRun.STATUS_RUNNING)

    async def close_spider(self, spider) -> None:
        await sync_to_async(self._sync_close_spider, thread_sensitive=False)(spider)

    def _sync_close_spider(self, spider) -> None:
        if not self.run:
            return

        status = IngestionRun.STATUS_SUCCESS
        if self.stats.failed:
            status = IngestionRun.STATUS_PARTIAL if (self.stats.created or self.stats.updated or self.stats.skipped) else IngestionRun.STATUS_FAILED

        finish_reason = "finished"
        if hasattr(spider, "crawler") and spider.crawler:
            finish_reason = spider.crawler.stats.get_value("finish_reason") or "finished"

        self.run.status = status
        self.run.finished_at = timezone.now()
        self.run.stats_json = {
            **self.stats.as_dict(),
            "close_reason": finish_reason,
        }
        self.run.save(update_fields=["status", "finished_at", "stats_json"])

    async def process_item(self, item, spider):
        self.stats.processed += 1
        if not self.run:
            raise RuntimeError("DjangoORMPipeline was not initialized")

        payload = dict(item)
        asin = (payload.get("asin") or "").strip()
        if not asin:
            await sync_to_async(self._push_review, thread_sensitive=False)(payload, "MISSING_ASIN", "ASIN is required for persistence")
            await sync_to_async(self._record_item, thread_sensitive=False)(None, IngestionRunItem.OUTCOME_SKIPPED, {"reason": "missing_asin"})
            self.stats.failed += 1
            return item

        current_price = self._to_halala(payload.get("current_price"))
        if current_price is None:
            await sync_to_async(self._push_review, thread_sensitive=False)(payload, "VALIDATION_ERROR", "current_price is required")
            await sync_to_async(self._record_item, thread_sensitive=False)(asin, IngestionRunItem.OUTCOME_FAILED, {"reason": "missing_current_price"})
            self.stats.failed += 1
            return item

        try:
            outcome = await sync_to_async(self._sync_process_item, thread_sensitive=False)(payload, asin, current_price)
            if outcome == IngestionRunItem.OUTCOME_CREATED:
                self.stats.created += 1
            elif outcome == IngestionRunItem.OUTCOME_UPDATED:
                self.stats.updated += 1
            else:
                self.stats.skipped += 1
        except Category.DoesNotExist as exc:
            await sync_to_async(self._push_review, thread_sensitive=False)(payload, "CATEGORY_MAP_FAIL", str(exc))
            await sync_to_async(self._record_item, thread_sensitive=False)(asin, IngestionRunItem.OUTCOME_FAILED, {"error": str(exc), "type": "CategoryMapFail"})
            self.stats.failed += 1
        except Exception as exc:
            await sync_to_async(self._push_review, thread_sensitive=False)(payload, "PERSISTENCE_ERROR", str(exc))
            await sync_to_async(self._record_item, thread_sensitive=False)(asin or None, IngestionRunItem.OUTCOME_FAILED, {"error": str(exc), "type": type(exc).__name__})
            self.stats.failed += 1

        return item

    def _sync_process_item(self, payload: dict[str, Any], asin: str, current_price: int) -> str:
        with transaction.atomic():
            category = self._resolve_category(payload)
            original_price = self._to_halala(payload.get("list_price"))

            deal_status, discount_percentage = self._compute_deal_status(current_price, original_price)
            defaults = {
                "category": category,
                "source_url": payload.get("product_url") or "",
                "title_ar": payload.get("title") or "",
                "title_en": None,
                "description_ar": None,
                "brand": None,
                "currency": payload.get("currency") or "SAR",
                "price_current": current_price,
                "price_original": original_price,
                "discount_percentage": discount_percentage,
                "deal_status": deal_status,
                "deal_expires_at": None,
                "rating_value": self._to_float(payload.get("rating")),
                "rating_count": self._to_int(payload.get("review_count")),
                "image_url": payload.get("image_url") or "",
                "image_alt_text": None,
                "slug": None,
                "extraction_meta": {
                    "category": payload.get("category"),
                    "page_number": payload.get("page_number"),
                    "badge_label": payload.get("badge_label"),
                    "badge_text": payload.get("badge_text"),
                    "coupon_text": payload.get("coupon_text"),
                    "delivery_info": payload.get("delivery_info"),
                    "is_sponsored": bool(payload.get("is_sponsored")),
                    "stock_status": payload.get("stock_status"),
                    "scraped_at": payload.get("scraped_at"),
                    "bought_past_month": payload.get("bought_past_month"),
                },
            }
            product, created = Product.objects.update_or_create(
                platform="amazon",
                source_product_id=asin,
                defaults=defaults,
            )

            # TODO: If cycle volume grows materially, pre-cache latest prices to avoid one query per item here.
            latest = PriceHistory.objects.filter(product=product).order_by("-captured_at").first()
            price_changed = latest is None or any(
                [
                    latest.price_current != current_price,
                    latest.price_original != original_price,
                    latest.deal_status != deal_status,
                ]
            )

            outcome = IngestionRunItem.OUTCOME_CREATED if created else IngestionRunItem.OUTCOME_UPDATED
            if price_changed:
                PriceHistory.objects.create(
                    product=product,
                    ingestion_run=self.run,
                    price_current=current_price,
                    price_original=original_price,
                    discount_percentage=discount_percentage,
                    deal_status=deal_status,
                    deal_expires_at=None,
                )
            elif not created:
                outcome = IngestionRunItem.OUTCOME_SKIPPED

            self._record_item(product.source_product_id, outcome)
            return outcome

    def _resolve_category(self, payload: dict[str, Any]) -> Category:
        category_name_ar = payload.get("category_name_ar")
        if category_name_ar and category_name_ar in self.categories_by_name:
            return self.categories_by_name[category_name_ar]

        spider_slug = payload.get("category_slug") or payload.get("category")
        django_slug = CATEGORY_SLUG_MAP.get(spider_slug, spider_slug)
        category = self.categories_by_slug.get(django_slug)
        if category:
            if category_name_ar:
                logger.debug(
                    "Category name_ar '%s' not found, resolved via slug '%s' -> '%s'",
                    category_name_ar,
                    spider_slug,
                    django_slug,
                )
            return category

        raise Category.DoesNotExist(f"Unknown category slug: {spider_slug}")

    def _push_review(self, payload: dict[str, Any], reason_code: str, reason_detail: str) -> None:
        ReviewQueue.objects.create(
            run=self.run,
            platform="amazon",
            source_product_id=payload.get("asin") or None,
            reason_code=reason_code,
            reason_detail=reason_detail,
            payload_json=payload,
        )

    def _record_item(self, source_product_id: str | None, outcome: str, error_details: dict[str, Any] | None = None) -> None:
        IngestionRunItem.objects.create(
            run=self.run,
            platform="amazon",
            source_product_id=source_product_id,
            outcome=outcome,
            error_details=error_details or {},
        )

    @staticmethod
    def _to_halala(value: Any) -> int | None:
        if value in (None, ""):
            return None
        return int(round(float(value) * HALALA_FACTOR))

    @staticmethod
    def _to_int(value: Any) -> int | None:
        if value in (None, ""):
            return None
        return int(str(value).replace(",", ""))

    @staticmethod
    def _to_float(value: Any) -> float | None:
        if value in (None, ""):
            return None
        return float(value)

    @staticmethod
    def _compute_deal_status(current_price: int, original_price: int | None) -> tuple[str, int]:
        if original_price is None or original_price <= current_price:
            return Product.DEAL_STANDARD, 0
        raw_discount = ((original_price - current_price) / original_price) * 100
        discount_percentage = max(1, min(100, int(round(raw_discount))))
        return Product.DEAL_ACTIVE, discount_percentage