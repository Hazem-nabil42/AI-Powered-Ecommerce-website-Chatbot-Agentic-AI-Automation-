"""Integration test: email notifier retry behavior on transient failure."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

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
class TestEmailNotifierRetries:
    @patch("apps.scraper.services.notifications.email_notifier.send_mail")
    def test_successful_send_records_sent_status(self, mock_send, alert):
        mock_send.return_value = 1
        notifier = EmailNotifier()
        result = notifier.send_alert_notification(alert.id)

        assert result["status"] == "sent"
        log = NotificationDispatchLog.objects.get(alert_id=alert.id)
        assert log.status == NotificationDispatchLog.STATUS_SENT

    @patch("apps.scraper.services.notifications.email_notifier.send_mail")
    def test_failed_send_records_failed_status_and_raises(self, mock_send, alert):
        mock_send.side_effect = Exception("SMTP connection refused")
        notifier = EmailNotifier()

        with pytest.raises(Exception, match="SMTP connection refused"):
            notifier.send_alert_notification(alert.id)

        log = NotificationDispatchLog.objects.get(alert_id=alert.id)
        assert log.status == NotificationDispatchLog.STATUS_FAILED
        assert "SMTP connection refused" in log.error_message
