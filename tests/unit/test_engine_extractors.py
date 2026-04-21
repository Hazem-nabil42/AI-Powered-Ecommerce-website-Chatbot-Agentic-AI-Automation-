from __future__ import annotations

from scrapy.http import HtmlResponse, Request

from apps.scraper.engine.extractors import extract_products, sanitize_text, translate_arabic_numerals


def make_response(html: str) -> HtmlResponse:
    request = Request(url="https://www.amazon.sa/s?k=test")
    return HtmlResponse(url=request.url, request=request, body=html.encode("utf-8"), encoding="utf-8")


def test_extract_products_reads_expected_fields() -> None:
    response = make_response(
        """
        <html>
          <body>
            <div data-component-type="s-search-result" data-asin="B012345678">
              <h2><span>Test RTL \u200f Product</span></h2>
              <a href="/dp/B012345678"></a>
              <img class="s-image" src="https://example.com/image.jpg" />
              <span class="a-price"><span class="a-offscreen">SAR 1,298.00</span></span>
              <span class="a-price a-text-price"><span class="a-offscreen">SAR 1,499.00</span></span>
              <div data-cy="reviews-block">
                <span class="a-size-small a-color-base">4.6</span>
                <a class="a-link-normal" aria-label="تقييمات ٢,٥٧٦"></a>
              </div>
              <span class="a-size-base a-color-secondary">تم شراء 50+ خلال الشهر الماضي</span>
              <span class="a-badge-label-inner">Best Seller</span>
              <span class="a-badge-text">Limited time deal</span>
              <span class="a-color-price">In stock</span>
              <div data-component-type="s-coupon-component">وفر 15 ريال</div>
              <span class="puis-sponsored-label-text"></span>
              <div data-cy="delivery-recipe"><span>توصيل مجاني</span></div>
            </div>
            <a class="s-pagination-next" href="/next"></a>
          </body>
        </html>
        """
    )

    products = list(extract_products(response, "electronics", 3))

    assert len(products) == 1
    product = products[0]
    assert product["asin"] == "B012345678"
    assert product["title"] == "Test RTL Product"
    assert product["product_url"] == "https://www.amazon.sa/dp/B012345678"
    assert product["image_url"] == "https://example.com/image.jpg"
    assert product["current_price"] == "1298.00"
    assert product["list_price"] == "1499.00"
    assert product["discount_amount"] == "201.0"
    assert product["discount_percentage"] == "13.4"
    assert product["rating"] == "4.6"
    assert product["review_count"] == "2576"
    assert product["bought_past_month"] == "تم شراء 50+ خلال الشهر الماضي"
    assert product["badge_label"] == "Best Seller"
    assert product["badge_text"] == "Limited time deal"
    assert product["stock_status"] == "In stock"
    assert product["coupon_text"] == "وفر 15 ريال"
    assert product["is_sponsored"] is True
    assert product["delivery_info"] == "توصيل مجاني"
    assert product["category"] == "electronics"
    assert product["page_number"] == 3
    assert product["currency"] == "SAR"
    assert product["scraped_at"]


def test_sanitize_text_and_arabic_numerals() -> None:
    assert sanitize_text("\u200fإلكترونيات  ") == "إلكترونيات"
    assert translate_arabic_numerals("١٢٣٤٥٦٧٨٩٠") == "1234567890"