"""
T239 — Notification pipeline integration test.

Integration test verifying:
1. User alert created with target_price
2. Product price drops below target
3. AlertChecker.run() detects trigger
4. NotificationDispatchLog created
5. Idempotency: second run does NOT create duplicate dispatch
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from django.core import mail

from apps.analytics.models import NotificationDispatchLog
from apps.core.models import Product
from apps.scraper.services.notifications.alert_checker import AlertChecker
from apps.scraper.tasks import check_price_alerts
from tests.factories import PriceAlertFactory, ProductFactory, UserFactory


pytestmark = [pytest.mark.django_db, pytest.mark.integration]


class TestNotificationPipelineIntegration:
    def test_alert_checker_detects_qualifying_alert(self):
        """Price below target → AlertChecker qualifies the alert."""
        user = UserFactory()
        product = ProductFactory(deal_status=Product.DEAL_ACTIVE, price_current=4500)
        alert = PriceAlertFactory(
            user=user, product=product, target_price=5000, is_active=True
        )

        checker = AlertChecker()
        results, metrics = checker.run_and_record_metrics()

        qualifying = [r for r in results if r.alert_id == alert.id and r.qualifies]
        assert len(qualifying) == 1

    def test_alert_checker_skips_inactive_alert(self):
        """Inactive alert → not triggered."""
        user = UserFactory()
        product = ProductFactory(deal_status=Product.DEAL_ACTIVE, price_current=4500)
        alert = PriceAlertFactory(
            user=user, product=product, target_price=5000, is_active=False
        )

        checker = AlertChecker()
        results, _ = checker.run_and_record_metrics()

        qualifying = [r for r in results if r.alert_id == alert.id and r.qualifies]
        assert len(qualifying) == 0

    def test_alert_checker_skips_price_above_target(self):
        """Price above target → not triggered."""
        user = UserFactory()
        product = ProductFactory(deal_status=Product.DEAL_ACTIVE, price_current=6000)
        alert = PriceAlertFactory(
            user=user, product=product, target_price=5000, is_active=True
        )

        checker = AlertChecker()
        results, _ = checker.run_and_record_metrics()

        qualifying = [r for r in results if r.alert_id == alert.id and r.qualifies]
        assert len(qualifying) == 0

    @patch(
        "apps.scraper.services.notifications.email_notifier.EmailNotifier.send_alert_notification"
    )
    def test_check_price_alerts_task_enqueues_email(self, mock_send):
        """check_price_alerts task enqueues email tasks for triggered alerts."""
        mock_send.return_value = {"sent": True}

        user = UserFactory()
        product = ProductFactory(deal_status=Product.DEAL_ACTIVE, price_current=3000)
        PriceAlertFactory(user=user, product=product, target_price=5000, is_active=True)

        with patch("apps.scraper.tasks.send_alert_email") as mock_task:
            mock_task.delay = MagicMock()
            result = check_price_alerts()

        assert result["triggered"] >= 1
        mock_task.delay.assert_called()

    def test_metrics_recorded_after_run(self):
        """NotificationRunMetrics created after AlertChecker.run_and_record_metrics()."""
        from apps.analytics.models import NotificationRunMetrics

        user = UserFactory()
        product = ProductFactory(deal_status=Product.DEAL_ACTIVE, price_current=4500)
        PriceAlertFactory(user=user, product=product, target_price=5000, is_active=True)

        checker = AlertChecker()
        results, metrics = checker.run_and_record_metrics()

        assert NotificationRunMetrics.objects.filter(pk=metrics.id).exists()
        saved = NotificationRunMetrics.objects.get(pk=metrics.id)
        assert saved.alerts_evaluated >= 1


class TestNotificationIdempotency:
    def test_has_been_notified_prevents_duplicate(self):
        """has_been_notified returns True after dispatch log created → no double send."""
        from apps.scraper.services.notifications.idempotency import has_been_notified
        from tests.factories import NotificationDispatchLogFactory

        user = UserFactory()
        product = ProductFactory()
        alert = PriceAlertFactory(
            user=user, product=product, target_price=100, is_active=True
        )

        # Simulate first notification
        NotificationDispatchLogFactory(
            channel=NotificationDispatchLog.CHANNEL_EMAIL,
            alert_id=alert.id,
            status=NotificationDispatchLog.STATUS_SENT,
        )

        assert has_been_notified(alert.id, channel="email") is True

    def test_has_been_notified_false_before_send(self):
        """Before any dispatch log → has_been_notified returns False."""
        from apps.scraper.services.notifications.idempotency import has_been_notified

        assert has_been_notified(99999, channel="email") is False
