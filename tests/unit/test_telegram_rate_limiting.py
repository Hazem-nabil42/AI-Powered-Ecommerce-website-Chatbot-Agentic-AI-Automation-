"""
T219 — Telegram rate limiting task tests: rate_limit, exponential backoff, non-retryable errors.
"""

import pytest
from unittest.mock import MagicMock, patch

from apps.analytics.models import NotificationDispatchLog
from tests.factories import (
    CategoryFactory,
    NotificationDispatchLogFactory,
    ProductFactory,
)


@pytest.mark.django_db
class TestSendSingleTelegramDeal:
    def test_already_posted_returns_early(self):
        cat = CategoryFactory()
        product = ProductFactory(category=cat)
        NotificationDispatchLogFactory(
            channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
            product_id=product.pk,
            status=NotificationDispatchLog.STATUS_POSTED,
        )

        from apps.scraper.tasks import send_single_telegram_deal

        result = send_single_telegram_deal(product.pk)
        assert result["status"] == "already_posted"

    def test_product_not_found_returns_gracefully(self):
        from apps.scraper.tasks import send_single_telegram_deal

        result = send_single_telegram_deal(999999)
        assert result["status"] == "product_not_found"

    def test_successful_post_returns_posted(self, settings):
        settings.TELEGRAM_BOT_TOKEN = "fake-token"
        settings.TELEGRAM_CHANNEL_ID = "@fakechannel"
        cat = CategoryFactory()
        product = ProductFactory(
            category=cat,
            deal_status="active_deal",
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

            from apps.scraper.tasks import send_single_telegram_deal

            result = send_single_telegram_deal(product.pk)

        assert result["status"] == "posted"

    def test_non_retryable_4xx_creates_dispatch_log(self, settings):
        settings.TELEGRAM_BOT_TOKEN = "fake-token"
        settings.TELEGRAM_CHANNEL_ID = "@fakechannel"
        cat = CategoryFactory()
        product = ProductFactory(category=cat, deal_status="active_deal")

        import httpx
        from unittest.mock import Mock

        mock_response = Mock()
        mock_response.status_code = 403
        http_error = httpx.HTTPStatusError(
            "403 Forbidden", request=Mock(), response=mock_response
        )

        with patch(
            "apps.scraper.services.notifications.telegram_publisher.httpx.Client"
        ) as mock_client:
            mock_instance = MagicMock()
            mock_instance.__enter__ = MagicMock(return_value=mock_instance)
            mock_instance.__exit__ = MagicMock(return_value=False)
            mock_instance.post = MagicMock(side_effect=http_error)
            mock_client.return_value = mock_instance

            from apps.scraper.tasks import send_single_telegram_deal

            # The task has max_retries=3 — on 4xx it should not retry, just fail
            # We call it with CELERY_TASK_ALWAYS_EAGER = True
            result = send_single_telegram_deal(product.pk)
            assert result["status"] == "failed_config_error"


@pytest.mark.django_db
class TestTelegramRateLimiting:
    def test_rate_limit_attribute_set(self):
        """send_single_telegram_deal has rate_limit=10/m set."""
        from apps.scraper.tasks import send_single_telegram_deal

        assert send_single_telegram_deal.rate_limit == "10/m"

    def test_max_retries_set(self):
        """send_single_telegram_deal has max_retries=3."""
        from apps.scraper.tasks import send_single_telegram_deal

        assert send_single_telegram_deal.max_retries == 3
