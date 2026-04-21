"""Integration tests: TelegramPublisher.send_deal failure and success logging."""
from __future__ import annotations

from unittest.mock import patch

import pytest

from apps.analytics.models import NotificationDispatchLog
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
class TestTelegramSendDealOutcomes:
    @patch("apps.scraper.services.notifications.telegram_publisher.TelegramPublisher._send_telegram_message")
    def test_send_deal_raises_on_failure(self, mock_send, active_deal):
        """send_deal() propagates exceptions so the Celery task can handle retries."""
        mock_send.side_effect = Exception("Telegram API timeout")

        with pytest.raises(Exception, match="Telegram API timeout"):
            TelegramPublisher().send_deal(active_deal)

        # No STATUS_POSTED log should exist after a failure
        assert not NotificationDispatchLog.objects.filter(
            product_id=active_deal.id,
            channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
            status=NotificationDispatchLog.STATUS_POSTED,
        ).exists()

    @patch("apps.scraper.services.notifications.telegram_publisher.TelegramPublisher._send_telegram_message")
    def test_send_deal_creates_posted_log_on_success(self, mock_send, active_deal):
        mock_send.return_value = True

        TelegramPublisher().send_deal(active_deal)

        log = NotificationDispatchLog.objects.get(
            product_id=active_deal.id,
            channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
        )
        assert log.status == NotificationDispatchLog.STATUS_POSTED
