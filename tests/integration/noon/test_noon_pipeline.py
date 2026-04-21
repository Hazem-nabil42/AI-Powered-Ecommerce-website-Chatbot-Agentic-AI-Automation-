from __future__ import annotations

import pytest

from apps.core.models import Category, Product
from apps.scraper.models import ReviewQueue
from apps.scraper.tasks import ingest_noon_category


@pytest.mark.django_db
def test_ingest_noon_category_persists_products(monkeypatch) -> None:
    from apps.scraper.plugins.noon.collector import NoonCollector

    Category.objects.create(name_ar="إلكترونيات", slug="electronics")

    def fake_collect(self, category_slug: str, max_pages: int = 5):
        yield {
            "platform": "noon",
            "source_product_id": "N12345678A",
            "title_ar": "اسم المنتج بالعربي",
            "title_en": "Product Name",
            "brand": "Samsung",
            "price_original_sar": 199.99,
            "price_current_sar": 149.99,
            "image_urls": ["https://f.nooncdn.com/p/v1/hash1/N.jpg"],
            "source_url": "https://www.noon.com/saudi-ar/product/N12345678A/p/",
            "source_category_slug": "electronics",
        }

    monkeypatch.setattr(NoonCollector, "collect_category", fake_collect)

    result = ingest_noon_category("electronics")
    product = Product.objects.get(platform="noon", source_product_id="N12345678A")

    assert result["platform"] == "noon"
    assert product.category.slug == "electronics"
    assert product.price_current == 14999
    assert product.source_url == "https://www.noon.com/saudi-ar/product/N12345678A/p/"
    assert product.affiliate_url == "https://www.noon.com/saudi-ar/product/N12345678A/p/"


@pytest.mark.django_db
def test_ingest_noon_category_sends_schema_drift_alert(monkeypatch) -> None:
    from apps.scraper.plugins.noon.collector import NoonCollector

    Category.objects.create(name_ar="إلكترونيات", slug="electronics")

    def fake_collect(self, category_slug: str, max_pages: int = 5):
        ReviewQueue.objects.create(
            run=self.run,
            platform="noon",
            source_product_id=None,
            reason_code="SCHEMA_DRIFT",
            reason_detail="SCHEMA_DRIFT",
            payload_json={"category_slug": category_slug},
        )
        if False:
            yield {}

    alerts = []
    monkeypatch.setattr(NoonCollector, "collect_category", fake_collect)
    monkeypatch.setattr("apps.scraper.tasks._send_noon_operator_alert", lambda event_type, category_slug, message: alerts.append((event_type, category_slug, message)))

    result = ingest_noon_category("electronics")

    assert result["status"] == "success"
    assert alerts == [
        (
            "SCHEMA_DRIFT",
            "electronics",
            "Structured data extraction returned no Noon hits. Recommended action: inspect self.__next_f.push payloads and parser markers.",
        )
    ]