from __future__ import annotations

from apps.scraper.orchestration.normalizer import ProductNormalizer


def test_noon_soft_reject_keeps_noon_platform_and_identifier() -> None:
    payload = ProductNormalizer().normalize(
        {
            "platform": "noon",
            "source_product_id": "N12345678A",
            "title_ar": "اسم المنتج",
            "title_en": "Product Name",
            "source_url": "https://www.noon.com/saudi-ar/product/N12345678A/p/",
            "source_category_slug": "unknown-noon-category",
            "image_urls": ["https://f.nooncdn.com/p/v1/hash1/N.jpg"],
        }
    )

    assert payload["platform"] == "noon"
    assert payload["source_product_id"] == "N12345678A"
    assert payload["source_category_label"] == "unknown-noon-category"
    assert payload["_soft_reject"]["reason_code"] == "unknown_category"


def test_noon_normalizer_keeps_source_and_affiliate_urls_separate(monkeypatch) -> None:
    monkeypatch.setenv("NOON_AFFILIATE_TEMPLATE", "https://tracking.example/click?u={url}")

    payload = ProductNormalizer().normalize(
        {
            "platform": "noon",
            "source_product_id": "N12345678A",
            "title_ar": "اسم المنتج",
            "title_en": "Product Name",
            "brand": "Brand",
            "price_original_sar": 200.0,
            "price_current_sar": 150.0,
            "image_urls": ["https://f.nooncdn.com/p/v1/hash1/N.jpg"],
            "source_url": "https://www.noon.com/saudi-ar/product/N12345678A/p/",
            "source_category_slug": "electronics",
        }
    )

    assert payload["source_url"] == "https://www.noon.com/saudi-ar/product/N12345678A/p/"
    assert payload["affiliate_url"].startswith("https://tracking.example/click?u=")