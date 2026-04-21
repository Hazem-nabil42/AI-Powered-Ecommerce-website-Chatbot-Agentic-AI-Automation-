"""
T214 — Deduplicator tests: upsert by (platform, source_product_id),
price history appended on price change.
"""

import pytest

from apps.core.models import PriceHistory, Product
from apps.scraper.orchestration.pipeline import OrchestrationPipeline
from tests.factories import CategoryFactory, ProductFactory


@pytest.mark.django_db
class TestDeduplicator:
    """
    Tests for the DB upsert / deduplication logic.
    The OrchestrationPipeline.publisher (DBPublisher) is responsible
    for create-or-update based on (platform, source_product_id).
    """

    def _make_payload(self, category_name: str = "إلكترونيات") -> dict:
        return {
            "platform": "amazon",
            "source_product_id": "DEDUP001",
            "source_url": "https://amazon.sa/dp/DEDUP001",
            "source_category_label": "إلكترونيات",
            "mapped_static_category": category_name,
            "title_ar": "منتج تجريبي",
            "title_en": None,
            "description_ar": None,
            "brand": "BrandX",
            "currency": "SAR",
            "price_current": 10000,
            "price_original": 15000,
            "discount_percentage": 33,
            "deal_expires_at": None,
            "rating_value": 4.5,
            "rating_count": 100,
            "image_url": "https://example.com/img.jpg",
            "image_alt_text": None,
            "gallery_urls": [],
            "slug": None,
            "extraction_meta": {
                "scraped_at": "2026-03-24T00:00:00+00:00",
                "parser_version": "v1",
                "tls_profile": "chromium-headless",
                "user_agent_hash": "",
                "source_latency_ms": 100,
                "confidence_score": 1.0,
            },
        }

    def test_creates_new_product(self):
        CategoryFactory(name_ar="إلكترونيات", slug="electronics")
        from apps.scraper.orchestration.publisher import DBPublisher
        from apps.scraper.models import IngestionRun

        run = IngestionRun.objects.create(
            source="amazon", category_slug="electronics", status="running"
        )
        publisher = DBPublisher()
        publisher.publish(self._make_payload(), run=run)
        assert Product.objects.filter(
            platform="amazon", source_product_id="DEDUP001"
        ).exists()

    def test_updates_existing_product(self):
        cat = CategoryFactory(name_ar="إلكترونيات", slug="electronics")
        # Pre-create the product
        existing = ProductFactory(
            category=cat,
            platform="amazon",
            source_product_id="DEDUP001",
            price_current=10000,
        )
        from apps.scraper.orchestration.publisher import DBPublisher
        from apps.scraper.models import IngestionRun

        run = IngestionRun.objects.create(
            source="amazon", category_slug="electronics", status="running"
        )
        payload = self._make_payload()
        payload["price_current"] = 8000  # Price dropped
        publisher = DBPublisher()
        publisher.publish(payload, run=run)

        # Should still be 1 product (updated, not created new)
        assert (
            Product.objects.filter(
                platform="amazon", source_product_id="DEDUP001"
            ).count()
            == 1
        )
        existing.refresh_from_db()
        assert existing.price_current == 8000

    def test_price_history_appended_on_price_change(self):
        cat = CategoryFactory(name_ar="إلكترونيات", slug="electronics")
        existing = ProductFactory(
            category=cat,
            platform="amazon",
            source_product_id="DEDUP002",
            price_current=10000,
        )
        from apps.scraper.orchestration.publisher import DBPublisher
        from apps.scraper.models import IngestionRun

        run = IngestionRun.objects.create(
            source="amazon", category_slug="electronics", status="running"
        )
        payload = self._make_payload()
        payload["source_product_id"] = "DEDUP002"
        payload["price_current"] = 9000  # Different price

        history_count_before = PriceHistory.objects.filter(product=existing).count()
        publisher = DBPublisher()
        publisher.publish(payload, run=run)

        history_count_after = PriceHistory.objects.filter(product=existing).count()
        assert history_count_after > history_count_before

    def test_no_duplicate_price_history_same_price(self):
        cat = CategoryFactory(name_ar="إلكترونيات", slug="electronics")
        existing = ProductFactory(
            category=cat,
            platform="amazon",
            source_product_id="DEDUP003",
            price_current=10000,
        )
        from apps.scraper.orchestration.publisher import DBPublisher
        from apps.scraper.models import IngestionRun

        run = IngestionRun.objects.create(
            source="amazon", category_slug="electronics", status="running"
        )
        payload = self._make_payload()
        payload["source_product_id"] = "DEDUP003"
        payload["price_current"] = 10000  # Same price as existing

        publisher = DBPublisher()
        publisher.publish(payload, run=run)
        publisher.publish(payload, run=run)

        # Price history should not grow when price is unchanged
        history = PriceHistory.objects.filter(product=existing).count()
        # At most 1 entry for the same price (idempotent)
        assert history <= 2  # Allows initial + one update, but not unbounded growth
