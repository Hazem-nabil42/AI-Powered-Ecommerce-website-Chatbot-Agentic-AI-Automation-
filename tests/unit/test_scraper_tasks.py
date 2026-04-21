"""
T229 — Scraper Celery tasks tests.

Tests for:
- deactivate_expired_deals_task: calls deactivate_expired_deals_logic, returns count
- check_price_alerts: runs AlertChecker, enqueues send_alert_email tasks
- send_alert_email: delegates to EmailNotifier.send_alert_notification
- post_telegram_deals: dispatches send_single_telegram_deal for qualifying products
- send_single_telegram_deal: idempotency guard, product-not-found, success, 4xx non-retry
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from apps.analytics.models import NotificationDispatchLog
from apps.core.models import Product
from apps.scraper.tasks import (
    check_price_alerts,
    deactivate_expired_deals_task,
    post_telegram_deals,
    send_alert_email,
    send_single_telegram_deal,
)
from tests.factories import NotificationDispatchLogFactory, ProductFactory


pytestmark = pytest.mark.django_db


class TestDeactivateExpiredDealsTask:
    @patch("apps.scraper.tasks.deactivate_expired_deals_logic")
    def test_calls_logic_and_returns_count(self, mock_logic):
        mock_logic.return_value = 5
        result = deactivate_expired_deals_task()
        assert result == 5
        mock_logic.assert_called_once()

    @patch("apps.scraper.tasks.deactivate_expired_deals_logic")
    def test_returns_zero_when_no_deals_expired(self, mock_logic):
        mock_logic.return_value = 0
        result = deactivate_expired_deals_task()
        assert result == 0


class TestCheckPriceAlertsTask:
    @patch("apps.scraper.tasks.send_alert_email")
    def test_runs_alert_checker_and_enqueues_emails(self, mock_send_task):
        mock_send_task.delay = MagicMock()

        mock_result = MagicMock()
        mock_result.qualifies = True
        mock_result.alert_id = 99

        mock_metrics = MagicMock()
        mock_metrics.alerts_evaluated = 10
        mock_metrics.alerts_triggered = 1
        mock_metrics.id = 1

        mock_checker = MagicMock()
        mock_checker.run_and_record_metrics.return_value = ([mock_result], mock_metrics)

        with patch("apps.scraper.tasks.AlertChecker", return_value=mock_checker):
            result = check_price_alerts()

        assert result["evaluated"] == 10
        assert result["triggered"] == 1
        mock_send_task.delay.assert_called_once_with(99)

    @patch("apps.scraper.tasks.send_alert_email")
    def test_no_triggered_alerts_no_emails_sent(self, mock_send_task):
        mock_send_task.delay = MagicMock()

        mock_result = MagicMock()
        mock_result.qualifies = False

        mock_metrics = MagicMock()
        mock_metrics.alerts_evaluated = 5
        mock_metrics.alerts_triggered = 0
        mock_metrics.id = 2

        mock_checker = MagicMock()
        mock_checker.run_and_record_metrics.return_value = ([mock_result], mock_metrics)

        with patch("apps.scraper.tasks.AlertChecker", return_value=mock_checker):
            result = check_price_alerts()

        mock_send_task.delay.assert_not_called()

    def test_exception_returns_error_dict(self):
        with patch(
            "apps.scraper.tasks.AlertChecker", side_effect=RuntimeError("db down")
        ):
            result = check_price_alerts()

        assert result["evaluated"] == 0
        assert "error" in result


class TestSendAlertEmailTask:
    @patch("apps.scraper.tasks.EmailNotifier")
    def test_delegates_to_notifier(self, MockNotifier):
        mock_notifier = MagicMock()
        MockNotifier.return_value = mock_notifier
        mock_notifier.send_alert_notification.return_value = {"sent": True}

        result = send_alert_email(alert_id=42)
        mock_notifier.send_alert_notification.assert_called_once_with(42)
        assert result == {"sent": True}


class TestPostTelegramDealsTask:
    @patch("apps.scraper.tasks.send_single_telegram_deal")
    def test_dispatches_qualifying_products(self, mock_single_task):
        mock_single_task.apply_async = MagicMock()

        ProductFactory(deal_status=Product.DEAL_ACTIVE, discount_percentage=30)
        ProductFactory(deal_status=Product.DEAL_ACTIVE, discount_percentage=50)

        result = post_telegram_deals()
        assert result["dispatched"] == 2
        assert mock_single_task.apply_async.call_count == 2

    @patch("apps.scraper.tasks.send_single_telegram_deal")
    def test_skips_below_threshold(self, mock_single_task):
        mock_single_task.apply_async = MagicMock()

        ProductFactory(
            deal_status=Product.DEAL_ACTIVE, discount_percentage=5
        )  # Below 10%

        result = post_telegram_deals()
        assert result["dispatched"] == 0
        assert result["skipped_below_threshold"] == 1
        mock_single_task.apply_async.assert_not_called()

    @patch("apps.scraper.tasks.send_single_telegram_deal")
    def test_skips_already_posted(self, mock_single_task):
        mock_single_task.apply_async = MagicMock()

        product = ProductFactory(
            deal_status=Product.DEAL_ACTIVE, discount_percentage=40
        )
        NotificationDispatchLogFactory(
            channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
            status=NotificationDispatchLog.STATUS_POSTED,
            product_id=product.id,
        )

        result = post_telegram_deals()
        assert result["dispatched"] == 0

    def test_exception_returns_error_dict(self):
        with patch("apps.scraper.tasks.Product", side_effect=RuntimeError("db down")):
            result = post_telegram_deals()

        assert result["dispatched"] == 0
        assert "error" in result


class TestSendSingleTelegramDealTask:
    def test_skips_already_posted_product(self):
        product = ProductFactory(deal_status=Product.DEAL_ACTIVE)
        NotificationDispatchLogFactory(
            channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
            status=NotificationDispatchLog.STATUS_POSTED,
            product_id=product.id,
        )

        result = send_single_telegram_deal(product_id=product.id)
        assert result["status"] == "already_posted"

    def test_returns_product_not_found(self):
        result = send_single_telegram_deal(product_id=99999)
        assert result["status"] == "product_not_found"

    @patch("apps.scraper.tasks.TelegramPublisher")
    def test_success_path(self, MockPublisher):
        mock_pub = MagicMock()
        MockPublisher.return_value = mock_pub
        mock_pub.send_deal.return_value = None

        product = ProductFactory(
            deal_status=Product.DEAL_ACTIVE, discount_percentage=25
        )
        result = send_single_telegram_deal(product_id=product.id)
        assert result["status"] == "posted"
        mock_pub.send_deal.assert_called_once_with(product)

    @patch("apps.scraper.tasks.TelegramPublisher")
    def test_4xx_non_retryable_creates_dispatch_log(self, MockPublisher):
        import httpx

        mock_pub = MagicMock()
        MockPublisher.return_value = mock_pub

        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 401
        http_error = httpx.HTTPStatusError(
            "401", request=MagicMock(), response=mock_response
        )
        mock_pub.send_deal.side_effect = http_error

        product = ProductFactory(
            deal_status=Product.DEAL_ACTIVE, discount_percentage=25
        )
        result = send_single_telegram_deal(product_id=product.id)

        assert result["status"] == "failed_config_error"
        assert NotificationDispatchLog.objects.filter(
            product_id=product.id,
            status=NotificationDispatchLog.STATUS_FAILED,
        ).exists()
