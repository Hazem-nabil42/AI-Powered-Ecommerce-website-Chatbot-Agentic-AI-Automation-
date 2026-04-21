"""
T216 — Alert checker tests: trigger/skip logic, idempotency, batch processing.
"""

import pytest
from django.utils import timezone

from apps.analytics.models import NotificationDispatchLog
from apps.scraper.services.notifications.alert_checker import (
    AlertChecker,
    AlertEvaluationResult,
)
from tests.factories import (
    CategoryFactory,
    NotificationDispatchLogFactory,
    PriceAlertFactory,
    ProductFactory,
    UserFactory,
)


@pytest.mark.django_db
class TestAlertChecker:
    def test_trigger_when_price_below_target(self):
        cat = CategoryFactory()
        product = ProductFactory(category=cat, price_current=4500)  # 45 SAR
        user = UserFactory()
        PriceAlertFactory(user=user, product=product, target_price=5000, is_active=True)

        checker = AlertChecker()
        results = checker.evaluate_alerts()

        qualified = [r for r in results if r.qualifies]
        assert len(qualified) == 1
        assert qualified[0].reason_code == "QUALIFIED"

    def test_skip_when_price_above_target(self):
        cat = CategoryFactory()
        product = ProductFactory(category=cat, price_current=6000)
        user = UserFactory()
        PriceAlertFactory(user=user, product=product, target_price=5000, is_active=True)

        checker = AlertChecker()
        results = checker.evaluate_alerts()

        qualified = [r for r in results if r.qualifies]
        assert len(qualified) == 0
        assert results[0].reason_code == "PRICE_NOT_BELOW_TARGET"

    def test_skip_inactive_alerts(self):
        cat = CategoryFactory()
        product = ProductFactory(category=cat, price_current=4000)
        user = UserFactory()
        PriceAlertFactory(
            user=user, product=product, target_price=5000, is_active=False
        )

        checker = AlertChecker()
        results = checker.evaluate_alerts()
        assert len(results) == 0  # Inactive alert excluded entirely

    def test_skip_already_notified_alerts(self):
        cat = CategoryFactory()
        product = ProductFactory(category=cat, price_current=4500)
        user = UserFactory()
        alert = PriceAlertFactory(
            user=user, product=product, target_price=5000, is_active=True
        )

        # Mark as already notified
        NotificationDispatchLogFactory(
            channel=NotificationDispatchLog.CHANNEL_EMAIL,
            alert_id=alert.pk,
            status=NotificationDispatchLog.STATUS_SENT,
        )

        checker = AlertChecker()
        results = checker.evaluate_alerts()

        assert results[0].qualifies is False
        assert results[0].reason_code == "ALREADY_NOTIFIED"

    def test_batch_processing(self):
        cat = CategoryFactory()
        user = UserFactory()
        for i in range(5):
            product = ProductFactory(
                category=cat, price_current=4500, source_product_id=f"BAT{i:04d}"
            )
            PriceAlertFactory(
                user=user, product=product, target_price=5000, is_active=True
            )

        checker = AlertChecker()
        results = checker.evaluate_alerts()
        assert len(results) == 5

    def test_run_and_record_metrics(self):
        cat = CategoryFactory()
        product = ProductFactory(category=cat, price_current=4500)
        user = UserFactory()
        PriceAlertFactory(user=user, product=product, target_price=5000, is_active=True)

        checker = AlertChecker()
        results, metrics = checker.run_and_record_metrics()

        assert metrics.pk is not None
        assert metrics.alerts_evaluated >= 1
        assert metrics.run_type == "alert_check"
