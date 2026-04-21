from __future__ import annotations

from pathlib import Path

from apps.scraper.orchestration.normalizer import ProductNormalizer
from apps.scraper.orchestration.validator import PayloadValidator
from apps.scraper.plugins.noon.parser import NoonParser


def test_noon_payload_matches_schema() -> None:
    parser = NoonParser()
    payload = parser.parse_product(
        {
            "sku": "N12345678A",
            "name": "اسم المنتج بالعربي",
            "name_en": "Product Name",
            "brand_code": "Samsung",
            "price": 199.99,
            "sale_price": 149.99,
            "image_keys": ["hash1"],
            "url": "/saudi-ar/product/N12345678A/p/",
            "source_category_slug": "electronics",
        }
    )
    normalized = ProductNormalizer().normalize(payload)
    result = PayloadValidator(Path("apps/scraper/schemas/scraper-product.schema.json")).validate(normalized)
    assert result["status"] == "valid"