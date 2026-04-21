"""Integration test: alert qualifies when current_price < target_price."""
from __future__ import annotations

import pytest
from django.utils import timezone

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
        price_current=15000,  # 150.00 SAR
        price_original=20000,  # 200.00 SAR
        discount_percentage=25,
        deal_status=Product.DEAL_ACTIVE,
        image_url="https://example.com/img.jpg",
    )


@pytest.fixture
def user(db):
    return User.objects.create_user(username="testuser", email="test@example.com", password="testpass123")


@pytest.fixture
def qualifying_alert(user, product):
    return UserProductAlert.objects.create(
        user=user,
        product=product,
        target_price=16000,  # 160.00 SAR — above current 150.00
        is_active=True,
    )


@pytest.mark.django_db
class TestAlertCheckerTrigger:
    def test_alert_qualifies_when_price_below_target(self, qualifying_alert, product):
        checker = AlertChecker()
        results = checker.evaluate_alerts()

        assert len(results) == 1
        result = results[0]
        assert result.qualifies is True
        assert result.alert_id == qualifying_alert.id
        assert result.product_id == product.id
        assert result.current_price_halala == 15000
        assert result.target_price_halala == 16000
        assert result.reason_code == "QUALIFIED"

    def test_alert_result_contains_evaluation_timestamp(self, qualifying_alert):
        checker = AlertChecker()
        results = checker.evaluate_alerts()

        assert len(results) == 1
        assert results[0].evaluated_at is not None

    def test_multiple_qualifying_alerts(self, user, product, qualifying_alert):
        user2 = User.objects.create_user(username="user2", email="user2@example.com", password="pass123")
        alert2 = UserProductAlert.objects.create(
            user=user2, product=product, target_price=18000, is_active=True,
        )
        checker = AlertChecker()
        results = checker.evaluate_alerts()

        qualifying = [r for r in results if r.qualifies]
        assert len(qualifying) == 2
