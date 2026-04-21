from __future__ import annotations

import scrapy


class ProductItem(scrapy.Item):
    asin = scrapy.Field()
    title = scrapy.Field()
    product_url = scrapy.Field()
    image_url = scrapy.Field()
    current_price = scrapy.Field()
    currency = scrapy.Field()
    list_price = scrapy.Field()
    discount_amount = scrapy.Field()
    discount_percentage = scrapy.Field()
    rating = scrapy.Field()
    review_count = scrapy.Field()
    bought_past_month = scrapy.Field()
    badge_label = scrapy.Field()
    badge_text = scrapy.Field()
    stock_status = scrapy.Field()
    coupon_text = scrapy.Field()
    is_sponsored = scrapy.Field()
    delivery_info = scrapy.Field()
    category = scrapy.Field()
    category_slug = scrapy.Field()
    category_name_ar = scrapy.Field()
    page_number = scrapy.Field()
    scraped_at = scrapy.Field()