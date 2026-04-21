from apps.scraper.orchestration.normalizer import ProductNormalizer


def test_normalizer_price_conversion_and_discount(sample_raw_product) -> None:
    payload = ProductNormalizer().normalize(sample_raw_product)
    assert payload["price_current"] == 19999
    assert payload["price_original"] == 24999
    assert payload["discount_percentage"] == 20


def test_normalizer_non_deal() -> None:
    raw = {
        "asin": "B012345678",
        "title": "منتج",
        "price_current": "100.00",
        "price_original": "100.00",
        "image": "https://example.com/x.jpg",
        "source_url": "https://amazon.sa/dp/B012345678",
        "category_label": "إلكترونيات",
    }
    payload = ProductNormalizer().normalize(raw)
    assert payload["discount_percentage"] == 0
    assert payload["price_original"] is None
