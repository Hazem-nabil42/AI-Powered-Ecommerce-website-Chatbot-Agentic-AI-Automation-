"""
T220 — Idempotency guard tests: has_been_posted, has_been_notified.
"""

import pytest

from apps.analytics.models import NotificationDispatchLog
from apps.scraper.services.notifications.idempotency import (
    has_been_notified,
    has_been_posted,
)
from tests.factories import (
    CategoryFactory,
    NotificationDispatchLogFactory,
    ProductFactory,
)


@pytest.mark.django_db
class TestHasBeenPosted:
    def test_returns_true_when_posted_log_exists(self):
        cat = CategoryFactory()
        product = ProductFactory(category=cat)
        NotificationDispatchLogFactory(
            channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
            product_id=product.pk,
            status=NotificationDispatchLog.STATUS_POSTED,
        )
        assert has_been_posted(product.pk) is True

    def test_returns_false_for_new_product(self):
        cat = CategoryFactory()
        product = ProductFactory(category=cat)
        assert has_been_posted(product.pk) is False

    def test_returns_false_for_failed_status(self):
        cat = CategoryFactory()
        product = ProductFactory(category=cat)
        NotificationDispatchLogFactory(
            channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
            product_id=product.pk,
            status=NotificationDispatchLog.STATUS_FAILED,
        )
        assert has_been_posted(product.pk) is False

    def test_channel_filtering_email_not_counted(self):
        cat = CategoryFactory()
        product = ProductFactory(category=cat)
        # Email log with sent status — should NOT count as telegram posted
        NotificationDispatchLogFactory(
            channel=NotificationDispatchLog.CHANNEL_EMAIL,
            product_id=product.pk,
            status=NotificationDispatchLog.STATUS_SENT,
        )
        assert has_been_posted(product.pk) is False


@pytest.mark.django_db
class TestHasBeenNotified:
    def test_returns_true_when_sent_log_exists(self):
        alert_id = 42
        NotificationDispatchLogFactory(
            channel=NotificationDispatchLog.CHANNEL_EMAIL,
            alert_id=alert_id,
            status=NotificationDispatchLog.STATUS_SENT,
        )
        assert has_been_notified(alert_id) is True

    def test_returns_false_for_new_alert(self):
        assert has_been_notified(99999) is False

    def test_returns_false_for_failed_status(self):
        alert_id = 55
        NotificationDispatchLogFactory(
            channel=NotificationDispatchLog.CHANNEL_EMAIL,
            alert_id=alert_id,
            status=NotificationDispatchLog.STATUS_FAILED,
        )
        assert has_been_notified(alert_id) is False
