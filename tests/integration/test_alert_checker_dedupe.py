"""Integration test: one-time dedupe — alert triggers only once per lifecycle."""
from __future__ import annotations

import pytest

from apps.analytics.models import NotificationDispatchLog
from apps.core.models import Category, Product, User, UserProductAlert
from apps.scraper.services.notifications.alert_checker import AlertChecker
from apps.scraper.services.notifications.idempotency import has_been_notified


@pytest.fixture
def category(db):
    return Category.objects.create(name_ar="إلكترونيات", slug="electronics")


@pytest.fixture
def product(category):
    return Product.objects.create(
        category=category,
        platform="amazon",
        source_product_id="B012345678",
        source_url="https://amazon.sa/dp/B012345678",
        title_ar="منتج تجريبي",
        price_current=15000,
        image_url="https://example.com/img.jpg",
    )


@pytest.fixture
def user(db):
    return User.objects.create_user(username="testuser", email="test@example.com", password="testpass123")


@pytest.fixture
def qualifying_alert(user, product):
    return UserProductAlert.objects.create(
        user=user, product=product, target_price=16000, is_active=True,
    )


@pytest.mark.django_db
class TestAlertCheckerDedupe:
    def test_alert_qualifies_on_first_run(self, qualifying_alert):
        checker = AlertChecker()
        results = checker.evaluate_alerts()

        qualifying = [r for r in results if r.qualifies]
        assert len(qualifying) == 1

    def test_alert_does_not_qualify_after_sent_notification(self, qualifying_alert):
        NotificationDispatchLog.objects.create(
            channel=NotificationDispatchLog.CHANNEL_EMAIL,
            alert_id=qualifying_alert.id,
            product_id=qualifying_alert.product_id,
            user_id=qualifying_alert.user_id,
            status=NotificationDispatchLog.STATUS_SENT,
            payload_json={},
        )

        checker = AlertChecker()
        results = checker.evaluate_alerts()

        qualifying = [r for r in results if r.qualifies]
        assert len(qualifying) == 0

    def test_has_been_notified_returns_true_after_sent(self, qualifying_alert):
        NotificationDispatchLog.objects.create(
            channel=NotificationDispatchLog.CHANNEL_EMAIL,
            alert_id=qualifying_alert.id,
            status=NotificationDispatchLog.STATUS_SENT,
            payload_json={},
        )

        assert has_been_notified(qualifying_alert.id) is True

    def test_has_been_notified_returns_false_when_only_failed(self, qualifying_alert):
        NotificationDispatchLog.objects.create(
            channel=NotificationDispatchLog.CHANNEL_EMAIL,
            alert_id=qualifying_alert.id,
            status=NotificationDispatchLog.STATUS_FAILED,
            payload_json={},
        )

        assert has_been_notified(qualifying_alert.id) is False
