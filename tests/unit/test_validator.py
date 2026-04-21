from pathlib import Path

from apps.scraper.orchestration.validator import PayloadValidator


SCHEMA_PATH = Path("apps/scraper/schemas/scraper-product.schema.json")


def _valid_payload() -> dict:
    return {
        "platform": "amazon",
        "source_product_id": "B012345678",
        "source_url": "https://amazon.sa/dp/B012345678",
        "source_category_label": "إلكترونيات",
        "mapped_static_category": "إلكترونيات",
        "title_ar": "منتج ممتاز",
        "currency": "SAR",
        "price_current": 10000,
        "price_original": 15000,
        "discount_percentage": 33,
        "deal_expires_at": None,
        "rating_value": 4.5,
        "rating_count": 10,
        "image_url": "https://example.com/image.jpg",
        "image_alt_text": None,
        "gallery_urls": [{"url": "https://example.com/image.jpg", "alt_text": None, "sort_order": 0}],
        "slug": None,
        "extraction_meta": {
            "scraped_at": "2026-03-19T00:00:00+00:00",
            "parser_version": "v1",
            "tls_profile": "chromium-headless",
            "user_agent_hash": "abc",
            "source_latency_ms": 123,
        },
    }


def test_validator_valid_payload_passes() -> None:
    validator = PayloadValidator(SCHEMA_PATH)
    result = validator.validate(_valid_payload())
    assert result["status"] == "valid"


def test_validator_missing_required_hard_reject() -> None:
    validator = PayloadValidator(SCHEMA_PATH)
    payload = _valid_payload()
    payload.pop("title_ar")
    result = validator.validate(payload)
    assert result["status"] == "hard_reject"


def test_validator_invalid_asin_reject() -> None:
    validator = PayloadValidator(SCHEMA_PATH)
    payload = _valid_payload()
    payload["source_product_id"] = "BAD"
    result = validator.validate(payload)
    assert result["status"] == "hard_reject"


def test_validator_soft_reject_routing() -> None:
    validator = PayloadValidator(SCHEMA_PATH)
    payload = _valid_payload()
    payload["_soft_reject"] = {"reason_code": "suspicious_economics", "reason_detail": "bad"}
    result = validator.validate(payload)
    assert result["status"] == "soft_reject"
