from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from django.db import transaction

from apps.core.models import Category, PriceHistory, Product, ProductImage
from apps.scraper.models import IngestionRun, IngestionRunItem, ReviewQueue


@dataclass
class PublishSummary:
    processed: int = 0
    created: int = 0
    updated: int = 0
    failed: int = 0


class DBPublisher:
    def upsert_products(
        self,
        payloads: Iterable[dict[str, Any]],
        run: IngestionRun | None = None,
    ) -> PublishSummary:
        summary = PublishSummary()

        for payload in payloads:
            summary.processed += 1
            try:
                with transaction.atomic():
                    product, created = self._upsert_product(payload)
                    self._sync_images(product, payload.get("gallery_urls", []))
                    self._append_history_on_change(product, payload)
                    if run:
                        IngestionRunItem.objects.create(
                            run=run,
                            platform=product.platform,
                            source_product_id=product.source_product_id,
                            outcome=IngestionRunItem.OUTCOME_CREATED if created else IngestionRunItem.OUTCOME_UPDATED,
                        )
                    if created:
                        summary.created += 1
                    else:
                        summary.updated += 1
            except Exception as exc:
                summary.failed += 1
                if run:
                    ReviewQueue.objects.create(
                        run=run,
                        platform=payload.get("platform", "amazon"),
                        source_product_id=payload.get("source_product_id"),
                        reason_code="PUBLISH_ERROR",
                        reason_detail=str(exc),
                        payload_json=payload,
                    )
                    IngestionRunItem.objects.create(
                        run=run,
                        platform=payload.get("platform", "amazon"),
                        source_product_id=payload.get("source_product_id"),
                        outcome=IngestionRunItem.OUTCOME_FAILED,
                        error_details={"error": str(exc), "type": type(exc).__name__},
                    )
        return summary

    def _upsert_product(self, payload: dict[str, Any]) -> tuple[Product, bool]:
        category = Category.objects.get(name_ar=payload["mapped_static_category"])
        defaults = {
            "category": category,
            "source_url": payload["source_url"],
            "affiliate_url": payload.get("affiliate_url") or payload["source_url"],
            "title_ar": payload["title_ar"],
            "title_en": payload.get("title_en"),
            "description_ar": payload.get("description_ar"),
            "brand": payload.get("brand"),
            "currency": payload.get("currency", "SAR"),
            "price_current": payload["price_current"],
            "price_original": payload.get("price_original"),
            "discount_percentage": payload.get("discount_percentage", 0),
            "deal_status": self._derive_deal_status(payload),
            "deal_expires_at": payload.get("deal_expires_at"),
            "rating_value": payload.get("rating_value"),
            "rating_count": payload.get("rating_count"),
            "image_url": payload.get("image_url"),
            "image_alt_text": payload.get("image_alt_text"),
            "slug": payload.get("slug"),
            "extraction_meta": payload.get("extraction_meta", {}),
        }
        product, created = Product.objects.update_or_create(
            platform=payload["platform"],
            source_product_id=payload["source_product_id"],
            defaults=defaults,
        )
        return product, created

    @staticmethod
    def _derive_deal_status(payload: dict[str, Any]) -> str:
        price_current = payload.get("price_current")
        price_original = payload.get("price_original")
        if price_original is not None and price_current is not None and price_original > price_current:
            return Product.DEAL_ACTIVE
        return Product.DEAL_STANDARD

    @staticmethod
    def _sync_images(product: Product, gallery_urls: list[dict[str, Any]]) -> None:
        existing_by_url = {img.url: img for img in ProductImage.objects.filter(product=product)}
        seen_urls: set[str] = set()

        for image in gallery_urls:
            url = image.get("url")
            if not url:
                continue
            seen_urls.add(url)
            defaults = {
                "alt_text": image.get("alt_text"),
                "sort_order": image.get("sort_order", 0),
            }

            existing = existing_by_url.get(url)
            if existing is None:
                ProductImage.objects.create(product=product, url=url, **defaults)
                continue

            updates: list[str] = []
            if existing.alt_text != defaults["alt_text"]:
                existing.alt_text = defaults["alt_text"]
                updates.append("alt_text")
            if existing.sort_order != defaults["sort_order"]:
                existing.sort_order = defaults["sort_order"]
                updates.append("sort_order")
            if updates:
                existing.save(update_fields=updates)

        stale_qs = ProductImage.objects.filter(product=product)
        if seen_urls:
            stale_qs = stale_qs.exclude(url__in=seen_urls)
        stale_qs.delete()

    @staticmethod
    def _append_history_on_change(product: Product, payload: dict[str, Any]) -> None:
        next_price_current = payload["price_current"]
        next_price_original = payload.get("price_original")
        next_discount = payload.get("discount_percentage", 0)
        next_deal_status = Product.DEAL_ACTIVE if next_price_original and next_price_original > next_price_current else Product.DEAL_STANDARD
        next_deal_expires_at = payload.get("deal_expires_at")

        latest = PriceHistory.objects.filter(product=product).order_by("-captured_at").first()
        has_change = latest is None or any(
            [
                latest.price_current != next_price_current,
                latest.price_original != next_price_original,
                latest.deal_status != next_deal_status,
            ]
        )
        if has_change:
            PriceHistory.objects.create(
                product=product,
                price_current=next_price_current,
                price_original=next_price_original,
                discount_percentage=next_discount,
                deal_status=next_deal_status,
                deal_expires_at=next_deal_expires_at,
            )
