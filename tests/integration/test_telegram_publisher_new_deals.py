"""Integration tests: Telegram dispatcher and send_deal filtering/posting behaviour."""
from __future__ import annotations

from unittest.mock import patch, MagicMock

import pytest
from django.utils import timezone

from apps.analytics.models import NotificationDispatchLog, NotificationRunMetrics
from apps.core.models import Category, Product
from apps.scraper.services.notifications.telegram_publisher import TelegramPublisher


@pytest.fixture
def category(db):
    return Category.objects.create(name_ar="إلكترونيات", slug="electronics")


@pytest.fixture
def active_deal(category):
    return Product.objects.create(
        category=category,
        platform="amazon",
        source_product_id="B012345678",
        source_url="https://amazon.sa/dp/B012345678",
        title_ar="سماعات بلوتوث",
        price_current=15000,
        price_original=20000,
        discount_percentage=25,
        deal_status=Product.DEAL_ACTIVE,
        image_url="https://example.com/img.jpg",
    )


@pytest.mark.django_db
class TestTelegramDispatcherNewDeals:
    @patch("apps.scraper.tasks.send_single_telegram_deal")
    def test_newly_active_deal_is_dispatched(self, mock_task, active_deal):
        """Dispatcher enqueues one task for an unposted active deal."""
        from apps.scraper.tasks import post_telegram_deals

        result = post_telegram_deals()

        assert result["dispatched"] == 1
        mock_task.apply_async.assert_called_once_with(
            args=[active_deal.id], countdown=0
        )

    @patch("apps.scraper.tasks.send_single_telegram_deal")
    def test_standard_product_is_not_dispatched(self, mock_task, category):
        Product.objects.create(
            category=category,
            platform="amazon",
            source_product_id="B999999999",
            source_url="https://amazon.sa/dp/B999999999",
            title_ar="منتج عادي",
            price_current=20000,
            discount_percentage=0,
            deal_status=Product.DEAL_STANDARD,
            image_url="https://example.com/img.jpg",
        )
        from apps.scraper.tasks import post_telegram_deals

        result = post_telegram_deals()

        assert result["dispatched"] == 0
        mock_task.apply_async.assert_not_called()

    @patch("apps.scraper.tasks.send_single_telegram_deal")
    def test_already_posted_deal_is_not_redispatched(self, mock_task, active_deal):
        NotificationDispatchLog.objects.create(
            channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
            product_id=active_deal.id,
            status=NotificationDispatchLog.STATUS_POSTED,
            payload_json={},
        )

        from apps.scraper.tasks import post_telegram_deals

        result = post_telegram_deals()

        assert result["dispatched"] == 0
        mock_task.apply_async.assert_not_called()


@pytest.mark.django_db
class TestTelegramSendDeal:
    @patch("apps.scraper.services.notifications.telegram_publisher.TelegramPublisher._send_telegram_message")
    def test_send_deal_posts_message_and_creates_log(self, mock_send, active_deal):
        mock_send.return_value = True

        TelegramPublisher().send_deal(active_deal)

        mock_send.assert_called_once()
        log = NotificationDispatchLog.objects.get(
            product_id=active_deal.id,
            channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
        )
        assert log.status == NotificationDispatchLog.STATUS_POSTED
