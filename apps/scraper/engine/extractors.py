from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timezone
from typing import Iterator

from .logger_setup import get_logger


logger = get_logger(__name__)

_PRICE_RE = re.compile(r"[\d,]+(?:\.\d+)?")
_REVIEW_COUNT_RE = re.compile(r"[\d,]+")
_RTL_MARKS = re.compile("[\u200f\u200e\u200b\u200c\u200d\u2069\u2068\u2067\u2066]")
_ARABIC_DIGIT_TABLE = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def sanitize_text(raw: str | None) -> str | None:
    if not raw:
        return None
    text = _RTL_MARKS.sub("", raw)
    text = unicodedata.normalize("NFKD", text)
    text = " ".join(text.split()).strip()
    return text or None


def translate_arabic_numerals(text: str | None) -> str | None:
    if not text:
        return None
    return text.translate(_ARABIC_DIGIT_TABLE)


def parse_price(text: str | None) -> str | None:
    text = translate_arabic_numerals(sanitize_text(text))
    if not text:
        return None
    match = _PRICE_RE.search(text)
    return match.group(0).replace(",", "") if match else None


def parse_review_count(text: str | None) -> str | None:
    text = translate_arabic_numerals(sanitize_text(text))
    if not text:
        return None
    match = _REVIEW_COUNT_RE.search(text)
    return match.group(0).replace(",", "") if match else None


def compute_discount(current: str | None, original: str | None) -> dict[str, str | None]:
    if not current or not original:
        return {"discount_amount": None, "discount_percentage": None}
    try:
        cur, orig = float(current), float(original)
        if orig > cur > 0:
            amount = round(orig - cur, 2)
            pct = round((amount / orig) * 100, 1)
            return {"discount_amount": str(amount), "discount_percentage": str(pct)}
    except (ValueError, ZeroDivisionError):
        pass
    return {"discount_amount": None, "discount_percentage": None}


def extract_products(response, category_slug: str, page_number: int) -> Iterator[dict[str, object]]:
    cards = response.css('div[data-component-type="s-search-result"]')
    if not cards:
        logger.warning("No product cards found on page %d of %s", page_number, category_slug)
        return

    now = datetime.now(timezone.utc).isoformat()

    for card in cards:
        try:
            asin = card.attrib.get("data-asin", "")
            if not asin:
                continue

            title_parts = card.css("h2 ::text").getall()
            title = sanitize_text(" ".join(title_parts)) if title_parts else None

            href = card.css('a[href*="/dp/"]::attr(href)').get()
            product_url = None
            if href:
                product_url = f"https://www.amazon.sa{href}" if href.startswith("/") else href

            image_url = card.css("img.s-image::attr(src)").get()
            current_price = parse_price(card.css(".a-price .a-offscreen::text").get())
            list_price = parse_price(card.css(".a-price.a-text-price .a-offscreen::text").get())
            discount = compute_discount(current_price, list_price)

            rating = sanitize_text(card.css('[data-cy="reviews-block"] .a-size-small.a-color-base::text').get())
            review_aria = card.css('[data-cy="reviews-block"] a[class*="a-link-normal"]::attr(aria-label)').get()
            review_count = parse_review_count(review_aria)

            bought_past_month = None
            for text in card.css(".a-size-base.a-color-secondary::text").getall():
                cleaned = sanitize_text(text) or ""
                if "شراء" in cleaned or "bought" in cleaned.lower():
                    bought_past_month = cleaned
                    break

            badge_label = sanitize_text(card.css(".a-badge-label-inner::text").get())
            badge_text = sanitize_text(card.css(".a-badge-text::text").get())
            stock_status = sanitize_text(card.css(".a-color-price::text").get())
            coupon_text = sanitize_text(card.css('[data-component-type="s-coupon-component"]::text').get())
            is_sponsored = bool(card.css(".puis-sponsored-label-text"))
            delivery_info = sanitize_text(" ".join(card.css('[data-cy="delivery-recipe"] ::text').getall()))

            yield {
                "asin": asin,
                "title": title,
                "current_price": current_price,
                "currency": "SAR",
                "list_price": list_price,
                "discount_amount": discount["discount_amount"],
                "discount_percentage": discount["discount_percentage"],
                "rating": rating,
                "review_count": review_count,
                "bought_past_month": bought_past_month,
                "badge_label": badge_label,
                "badge_text": badge_text,
                "stock_status": stock_status,
                "coupon_text": coupon_text,
                "is_sponsored": is_sponsored,
                "delivery_info": delivery_info,
                "image_url": image_url,
                "product_url": product_url,
                "category": category_slug,
                "page_number": page_number,
                "scraped_at": now,
            }
        except Exception as exc:
            logger.error("Failed to extract product card: %s", exc, exc_info=True)


def has_next_page(response) -> bool:
    next_btn = response.css(".s-pagination-next")
    if not next_btn:
        return False
    classes = next_btn.attrib.get("class", "")
    return "s-pagination-disabled" not in classes