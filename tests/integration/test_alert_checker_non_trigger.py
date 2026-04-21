"""Integration test: alert does NOT qualify when current_price >= target_price."""
from __future__ import annotations

import pytest

from apps.core.models import Category, Product, User, UserProductAlert
from apps.scraper.services.notifications.alert_checker import AlertChecker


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
        price_current=20000,  # 200.00 SAR
        price_original=20000,
        discount_percentage=0,
        deal_status=Product.DEAL_STANDARD,
        image_url="https://example.com/img.jpg",
    )


@pytest.fixture
def user(db):
    return User.objects.create_user(username="testuser", email="test@example.com", password="testpass123")


@pytest.mark.django_db
class TestAlertCheckerNonTrigger:
    def test_alert_does_not_qualify_when_price_equal_to_target(self, user, product):
        alert = UserProductAlert.objects.create(
            user=user, product=product, target_price=20000, is_active=True,
        )
        checker = AlertChecker()
        results = checker.evaluate_alerts()

        assert len(results) == 1
        assert results[0].qualifies is False
        assert results[0].reason_code == "PRICE_NOT_BELOW_TARGET"

    def test_alert_does_not_qualify_when_price_above_target(self, user, product):
        alert = UserProductAlert.objects.create(
            user=user, product=product, target_price=15000, is_active=True,
        )
        checker = AlertChecker()
        results = checker.evaluate_alerts()

        assert len(results) == 1
        assert results[0].qualifies is False
        assert results[0].reason_code == "PRICE_NOT_BELOW_TARGET"

    def test_inactive_alert_is_skipped(self, user, product):
        alert = UserProductAlert.objects.create(
            user=user, product=product, target_price=25000, is_active=False,
        )
        checker = AlertChecker()
        results = checker.evaluate_alerts()

        assert len(results) == 0
