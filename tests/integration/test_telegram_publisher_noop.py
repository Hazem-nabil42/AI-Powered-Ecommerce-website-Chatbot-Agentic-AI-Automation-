"""Integration test: Telegram dispatcher no-op when no qualifying deals."""
from __future__ import annotations

from unittest.mock import patch

import pytest

from apps.core.models import Category, Product


@pytest.fixture
def category(db):
    return Category.objects.create(name_ar="إلكترونيات", slug="electronics")


@pytest.mark.django_db
class TestTelegramDispatcherNoop:
    @patch("apps.scraper.tasks.send_single_telegram_deal")
    def test_no_deals_results_in_zero_dispatches(self, mock_task, category):
        """No active deals in DB → dispatcher enqueues nothing."""
        from apps.scraper.tasks import post_telegram_deals

        result = post_telegram_deals()

        assert result["dispatched"] == 0
        mock_task.apply_async.assert_not_called()

    @patch("apps.scraper.tasks.send_single_telegram_deal")
    def test_only_expired_deals_are_not_dispatched(self, mock_task, category):
        Product.objects.create(
            category=category,
            platform="amazon",
            source_product_id="BEXPIRED01",
            source_url="https://amazon.sa/dp/BEXPIRED01",
            title_ar="عرض منتهي",
            price_current=15000,
            price_original=20000,
            discount_percentage=25,
            deal_status=Product.DEAL_EXPIRED,
            image_url="https://example.com/img.jpg",
        )

        from apps.scraper.tasks import post_telegram_deals

        result = post_telegram_deals()

        assert result["dispatched"] == 0
        mock_task.apply_async.assert_not_called()
