"""Unit test: Arabic email payload rendering."""
from __future__ import annotations

import pytest

from apps.scraper.services.notifications.templates import (
    render_alert_email_body,
    render_alert_email_subject,
)


class TestEmailPayloadRendering:
    def test_subject_contains_product_title(self):
        subject = render_alert_email_subject("سماعات بلوتوث")
        assert "سماعات بلوتوث" in subject
        assert "تنبيه سعر" in subject

    def test_body_contains_prices_in_sar(self):
        body = render_alert_email_body(
            product_title="سماعات بلوتوث",
            current_price_halala=15000,
            target_price_halala=16000,
            product_url="https://amazon.sa/dp/B012345678",
        )
        assert "150.00" in body  # 15000 halalas = 150.00 SAR
        assert "160.00" in body  # 16000 halalas = 160.00 SAR

    def test_body_contains_product_url(self):
        url = "https://amazon.sa/dp/B012345678"
        body = render_alert_email_body(
            product_title="منتج",
            current_price_halala=10000,
            target_price_halala=12000,
            product_url=url,
        )
        assert url in body

    def test_body_is_arabic(self):
        body = render_alert_email_body(
            product_title="منتج",
            current_price_halala=10000,
            target_price_halala=12000,
            product_url="https://example.com",
        )
        assert "مرحباً" in body
        assert "المنتج" in body
        assert "السعر الحالي" in body
        assert "السعر المستهدف" in body

    def test_body_contains_team_signature(self):
        body = render_alert_email_body(
            product_title="منتج",
            current_price_halala=10000,
            target_price_halala=12000,
            product_url="https://example.com",
        )
        assert "دليل" in body
