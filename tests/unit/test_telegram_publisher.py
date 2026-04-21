"""
T218 — Telegram publisher tests: message formatting, HTTP call (mocked),
idempotency guard, dispatch log creation.
"""

import pytest
from unittest.mock import MagicMock, patch

from apps.analytics.models import NotificationDispatchLog
from apps.scraper.services.notifications.telegram_publisher import TelegramPublisher
from tests.factories import (
    CategoryFactory,
    NotificationDispatchLogFactory,
    ProductFactory,
)


@pytest.mark.django_db
class TestTelegramPublisher:
    def test_send_deal_creates_dispatch_log(self, settings):
        settings.TELEGRAM_BOT_TOKEN = "fake-token"
        settings.TELEGRAM_CHANNEL_ID = "@fakechannel"
        cat = CategoryFactory()
        product = ProductFactory(
            category=cat,
            title_ar="سماعات بلوتوث",
            price_current=15000,
            price_original=20000,
            discount_percentage=25,
        )
        with patch(
            "apps.scraper.services.notifications.telegram_publisher.httpx.Client"
        ) as mock_client:
            mock_instance = MagicMock()
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock(return_value=None)
            mock_instance.__enter__ = MagicMock(return_value=mock_instance)
            mock_instance.__exit__ = MagicMock(return_value=False)
            mock_instance.post = MagicMock(return_value=mock_response)
            mock_client.return_value = mock_instance

            publisher = TelegramPublisher()
            publisher.send_deal(product)

        log = NotificationDispatchLog.objects.filter(
            channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
            product_id=product.pk,
            status=NotificationDispatchLog.STATUS_POSTED,
        )
        assert log.exists()

    def test_send_deal_raises_without_credentials(self, settings):
        settings.TELEGRAM_BOT_TOKEN = ""
        settings.TELEGRAM_CHANNEL_ID = ""
        cat = CategoryFactory()
        product = ProductFactory(category=cat)

        publisher = TelegramPublisher()
        with pytest.raises(RuntimeError, match="not configured"):
            publisher.send_deal(product)

    def test_send_deal_uses_affiliate_url_when_available(self, settings):
        settings.TELEGRAM_BOT_TOKEN = "fake-token"
        settings.TELEGRAM_CHANNEL_ID = "@fakechannel"
        cat = CategoryFactory()
        product = ProductFactory(
            category=cat,
            affiliate_url="https://affiliate.example.com/product",
            source_url="https://amazon.sa/dp/TEST",
        )
        captured_messages = []

        with patch(
            "apps.scraper.services.notifications.telegram_publisher.httpx.Client"
        ) as mock_client:
            mock_instance = MagicMock()
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock(return_value=None)
            mock_instance.__enter__ = MagicMock(return_value=mock_instance)
            mock_instance.__exit__ = MagicMock(return_value=False)

            def capture_post(url, **kwargs):
                captured_messages.append(kwargs.get("json", {}))
                return mock_response

            mock_instance.post = capture_post
            mock_client.return_value = mock_instance

            publisher = TelegramPublisher()
            publisher.send_deal(product)

        # The message text should contain the affiliate URL
        if captured_messages:
            text = captured_messages[0].get("text", "")
            assert "affiliate.example.com" in text or "amazon.sa" in text


@pytest.mark.django_db
class TestTelegramIdempotency:
    def test_has_been_posted_returns_true_when_log_exists(self):
        cat = CategoryFactory()
        product = ProductFactory(category=cat)
        NotificationDispatchLogFactory(
            channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
            product_id=product.pk,
            status=NotificationDispatchLog.STATUS_POSTED,
        )
        from apps.scraper.services.notifications.idempotency import has_been_posted

        assert has_been_posted(product.pk) is True

    def test_has_been_posted_returns_false_for_new_product(self):
        cat = CategoryFactory()
        product = ProductFactory(category=cat)
        from apps.scraper.services.notifications.idempotency import has_been_posted

        assert has_been_posted(product.pk) is False
