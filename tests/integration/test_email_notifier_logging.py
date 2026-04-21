"""Integration test: email dispatch log persistence."""
from __future__ import annotations

from unittest.mock import patch

import pytest

from apps.analytics.models import NotificationDispatchLog
from apps.core.models import Category, Product, User, UserProductAlert
from apps.scraper.services.notifications.email_notifier import EmailNotifier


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
        title_ar="سماعات بلوتوث",
        price_current=15000,
        image_url="https://example.com/img.jpg",
    )


@pytest.fixture
def user(db):
    return User.objects.create_user(username="testuser", email="test@example.com", password="testpass123")


@pytest.fixture
def alert(user, product):
    return UserProductAlert.objects.create(
        user=user, product=product, target_price=16000, is_active=True,
    )


@pytest.mark.django_db
class TestEmailNotifierLogging:
    @patch("apps.scraper.services.notifications.email_notifier.send_mail")
    def test_dispatch_log_created_on_send(self, mock_send, alert, user, product):
        mock_send.return_value = 1
        notifier = EmailNotifier()
        notifier.send_alert_notification(alert.id)

        log = NotificationDispatchLog.objects.get(alert_id=alert.id)
        assert log.channel == NotificationDispatchLog.CHANNEL_EMAIL
        assert log.user_id == user.id
        assert log.product_id == product.id
        assert log.status == NotificationDispatchLog.STATUS_SENT

    @patch("apps.scraper.services.notifications.email_notifier.send_mail")
    def test_dispatch_log_contains_payload(self, mock_send, alert):
        mock_send.return_value = 1
        notifier = EmailNotifier()
        notifier.send_alert_notification(alert.id)

        log = NotificationDispatchLog.objects.get(alert_id=alert.id)
        assert "current_price_halala" in log.payload_json
        assert "target_price_halala" in log.payload_json

    @patch("apps.scraper.services.notifications.email_notifier.send_mail")
    def test_failed_dispatch_log_contains_error(self, mock_send, alert):
        mock_send.side_effect = Exception("Connection timeout")
        notifier = EmailNotifier()

        with pytest.raises(Exception, match="Connection timeout"):
            notifier.send_alert_notification(alert.id)

        log = NotificationDispatchLog.objects.get(alert_id=alert.id)
        assert log.status == NotificationDispatchLog.STATUS_FAILED
        assert log.error_message is not None
        assert "Connection timeout" in log.error_message
