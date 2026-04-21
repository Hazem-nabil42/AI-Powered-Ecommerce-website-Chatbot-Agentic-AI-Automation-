from __future__ import annotations

from apps.scraper.plugins.noon.parser import NoonParser


def test_parse_listing_page_extracts_hits_from_rsc_payload() -> None:
    parser = NoonParser()
    html = '''
    <html><body>
      <script>self.__next_f.push([1,"{\\"hits\\":[{\\"sku\\":\\"N123\\",\\"name\\":\\"هاتف\\",\\"name_en\\":\\"Phone\\",\\"brand_code\\":\\"Acme\\",\\"price\\":199.99,\\"sale_price\\":149.99,\\"image_keys\\":[\\"abc\\"],\\"url\\":\\"/saudi-ar/product/N123/p/\\"}]}" ])</script>
    </body></html>
    '''

    rows = parser.parse_listing_page(html)

    assert len(rows) == 1
    assert rows[0]["sku"] == "N123"


def test_parse_listing_page_returns_empty_without_marker() -> None:
    parser = NoonParser()
    assert parser.parse_listing_page("<html><body><script>self.__next_f.push([1,\"{}\"])</script></body></html>") == []


def test_parse_listing_page_falls_back_to_object_parsing_when_array_decode_fails() -> None:
        parser = NoonParser()
        html = '''
        <html><body>
            <script>self.__next_f.push([1,"{\\"hits\\":[{\\"sku\\":\\"N123\\",\\"name\\":\\"هاتف\\",\\"price\\":199.99,\\"url\\":\\"/saudi-ar/product/N123/p/\\"},$L3,{\\"sku\\":\\"N124\\",\\"name\\":\\"ساعة\\",\\"price\\":99.99,\\"url\\":\\"/saudi-ar/product/N124/p/\\"}]}" ])</script>
        </body></html>
        '''

        rows = parser.parse_listing_page(html)

        assert [row["sku"] for row in rows] == ["N123", "N124"]


def test_parse_listing_page_unescapes_common_rsc_escape_sequences() -> None:
        parser = NoonParser()
        html = '''
        <html><body>
            <script>self.__next_f.push([1,"{\\"hits\\":[{\\"sku\\":\\"N125\\",\\"name\\":\\"هاتف\\\\nلوحي\\",\\"name_en\\":\\"Tablet\\\\tPro\\",\\"price\\":199.99,\\"url\\":\\"/saudi-ar/product/N125/p/\\"}]}" ])</script>
        </body></html>
        '''

        rows = parser.parse_listing_page(html)

        assert rows[0]["name"] == "هاتف\nلوحي"
        assert rows[0]["name_en"] == "Tablet\tPro"


def test_parse_product_normalizes_expected_fields() -> None:
    parser = NoonParser()
    product = parser.parse_product(
        {
            "sku": "N12345678A",
            "name": "اسم المنتج بالعربي",
            "name_en": "Product Name",
            "brand_code": "Samsung",
            "price": 199.99,
            "sale_price": 149.99,
            "image_keys": ["hash1", "hash2"],
            "url": "/saudi-ar/product/N12345678A/p/",
            "is_buyable": True,
            "source_category_slug": "electronics",
        }
    )

    assert product == {
        "platform": "noon",
        "source_product_id": "N12345678A",
        "title_ar": "اسم المنتج بالعربي",
        "title_en": "Product Name",
        "brand": "Samsung",
        "price_original_sar": 199.99,
        "price_current_sar": 149.99,
        "image_urls": [
            "https://f.nooncdn.com/p/v1/hash1/N.jpg",
            "https://f.nooncdn.com/p/v1/hash2/N.jpg",
        ],
        "source_url": "https://www.noon.com/saudi-ar/product/N12345678A/p/",
        "stock_available": True,
        "source_category_slug": "electronics",
        "source_subcategory": None,
        "rating_value": None,
        "rating_count": None,
    }


def test_parse_product_returns_none_for_missing_required_fields() -> None:
    parser = NoonParser()
    assert parser.parse_product({"sku": "", "name": "", "price": None, "url": ""}) is None