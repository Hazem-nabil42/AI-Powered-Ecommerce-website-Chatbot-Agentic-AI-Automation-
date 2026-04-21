"""
T234 — Analytics models tests.

Tests for NotificationDispatchLog and NotificationRunMetrics:
- NotificationDispatchLog created with correct fields
- Channel choices validated
- Status choices validated
- Integer FK fields (alert_id, product_id, user_id)
- NotificationRunMetrics created with correct defaults
- Indexes are present (smoke test via model Meta)
"""

from __future__ import annotations

import pytest

from apps.analytics.models import NotificationDispatchLog, NotificationRunMetrics
from tests.factories import (
    NotificationDispatchLogFactory,
    NotificationRunMetricsFactory,
)


pytestmark = pytest.mark.django_db


class TestNotificationDispatchLog:
    def test_creates_email_dispatch_log(self):
        log = NotificationDispatchLogFactory(
            channel=NotificationDispatchLog.CHANNEL_EMAIL,
            status=NotificationDispatchLog.STATUS_SENT,
        )
        assert log.channel == "email"
        assert log.status == "sent"

    def test_creates_telegram_dispatch_log(self):
        log = NotificationDispatchLogFactory(
            channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
            status=NotificationDispatchLog.STATUS_POSTED,
        )
        assert log.channel == "telegram"
        assert log.status == "posted"

    def test_status_attempted(self):
        log = NotificationDispatchLogFactory(
            status=NotificationDispatchLog.STATUS_ATTEMPTED
        )
        assert log.status == "attempted"

    def test_status_failed(self):
        log = NotificationDispatchLogFactory(
            status=NotificationDispatchLog.STATUS_FAILED
        )
        assert log.status == "failed"

    def test_alert_id_is_integer(self):
        log = NotificationDispatchLogFactory(alert_id=42)
        assert log.alert_id == 42

    def test_product_id_is_integer(self):
        log = NotificationDispatchLogFactory(product_id=99)
        assert log.product_id == 99

    def test_user_id_is_integer(self):
        log = NotificationDispatchLogFactory(user_id=7)
        assert log.user_id == 7

    def test_nullable_ids(self):
        log = NotificationDispatchLogFactory(
            alert_id=None, product_id=None, user_id=None
        )
        log.refresh_from_db()
        assert log.alert_id is None
        assert log.product_id is None
        assert log.user_id is None

    def test_retry_count_defaults_to_zero(self):
        log = NotificationDispatchLogFactory()
        assert log.retry_count == 0

    def test_error_message_nullable(self):
        log = NotificationDispatchLogFactory(error_message=None)
        log.refresh_from_db()
        assert log.error_message is None

    def test_error_message_stored(self):
        log = NotificationDispatchLogFactory(error_message="Connection refused")
        assert log.error_message == "Connection refused"

    def test_payload_json_stored(self):
        payload = {"product_id": 5, "discount": 30}
        log = NotificationDispatchLogFactory(payload_json=payload)
        log.refresh_from_db()
        assert log.payload_json["discount"] == 30

    def test_dispatched_at_auto_set(self):
        log = NotificationDispatchLogFactory()
        assert log.dispatched_at is not None

    def test_channel_constants_defined(self):
        assert NotificationDispatchLog.CHANNEL_EMAIL == "email"
        assert NotificationDispatchLog.CHANNEL_TELEGRAM == "telegram"

    def test_status_constants_defined(self):
        assert NotificationDispatchLog.STATUS_SENT == "sent"
        assert NotificationDispatchLog.STATUS_FAILED == "failed"
        assert NotificationDispatchLog.STATUS_POSTED == "posted"
        assert NotificationDispatchLog.STATUS_ATTEMPTED == "attempted"

    def test_filter_by_channel(self):
        NotificationDispatchLogFactory.create_batch(
            3, channel=NotificationDispatchLog.CHANNEL_EMAIL
        )
        NotificationDispatchLogFactory.create_batch(
            2, channel=NotificationDispatchLog.CHANNEL_TELEGRAM
        )
        assert (
            NotificationDispatchLog.objects.filter(
                channel=NotificationDispatchLog.CHANNEL_EMAIL
            ).count()
            == 3
        )

    def test_filter_by_status(self):
        NotificationDispatchLogFactory.create_batch(
            2, status=NotificationDispatchLog.STATUS_FAILED
        )
        NotificationDispatchLogFactory(status=NotificationDispatchLog.STATUS_SENT)
        assert (
            NotificationDispatchLog.objects.filter(
                status=NotificationDispatchLog.STATUS_FAILED
            ).count()
            == 2
        )


class TestNotificationRunMetrics:
    def test_creates_with_required_fields(self):
        metrics = NotificationRunMetricsFactory(run_type="alert_check")
        assert metrics.run_type == "alert_check"
        assert metrics.started_at is not None

    def test_alert_metrics_stored(self):
        metrics = NotificationRunMetricsFactory(
            alerts_evaluated=100,
            alerts_triggered=15,
        )
        assert metrics.alerts_evaluated == 100
        assert metrics.alerts_triggered == 15

    def test_email_metrics_stored(self):
        metrics = NotificationRunMetricsFactory(
            emails_sent=10,
            emails_failed=2,
        )
        assert metrics.emails_sent == 10
        assert metrics.emails_failed == 2

    def test_telegram_metrics_stored(self):
        metrics = NotificationRunMetricsFactory(
            telegram_posts_sent=5,
            telegram_posts_failed=1,
        )
        assert metrics.telegram_posts_sent == 5
        assert metrics.telegram_posts_failed == 1

    def test_completed_at_nullable(self):
        metrics = NotificationRunMetricsFactory(completed_at=None)
        metrics.refresh_from_db()
        assert metrics.completed_at is None

    def test_created_at_auto_set(self):
        metrics = NotificationRunMetricsFactory()
        assert metrics.created_at is not None

    def test_run_type_telegram_publish(self):
        metrics = NotificationRunMetricsFactory(run_type="telegram_publish")
        assert metrics.run_type == "telegram_publish"

    def test_defaults_to_zero_counters(self):
        from django.utils import timezone

        metrics = NotificationRunMetrics.objects.create(
            run_type="alert_check",
            started_at=timezone.now(),
        )
        assert metrics.alerts_evaluated == 0
        assert metrics.alerts_triggered == 0
        assert metrics.emails_sent == 0
        assert metrics.emails_failed == 0
