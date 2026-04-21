"""Unit tests for deal_lifecycle — deactivate_expired_deals_logic()."""
from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.core.models import Category, Product
from apps.scraper.services.deal_lifecycle import deactivate_expired_deals_logic


@pytest.fixture
def category(db):
    return Category.objects.create(name_ar="إلكترونيات", slug="electronics")


@pytest.fixture
def _make_product(category):
    """Factory helper."""
    counter = 0

    def _create(**overrides):
        nonlocal counter
        counter += 1
        defaults = dict(
            category=category,
            platform="amazon",
            source_product_id=f"EXP{counter}",
            source_url=f"https://amazon.sa/dp/EXP{counter}",
            title_ar="منتج",
            price_current=10000,
            image_url="https://example.com/img.jpg",
        )
        defaults.update(overrides)
        return Product.objects.create(**defaults)

    return _create


@pytest.mark.django_db
class TestDeactivateExpiredDealsLogic:
    def test_expired_active_deal_deactivated(self, _make_product):
        p = _make_product(
            deal_status=Product.DEAL_ACTIVE,
            deal_expires_at=timezone.now() - timedelta(hours=1),
            discount_percentage=25,
        )
        count = deactivate_expired_deals_logic()
        assert count == 1
        p.refresh_from_db()
        assert p.deal_status == Product.DEAL_EXPIRED
        assert p.discount_percentage == 0

    def test_non_expired_deal_untouched(self, _make_product):
        p = _make_product(
            deal_status=Product.DEAL_ACTIVE,
            deal_expires_at=timezone.now() + timedelta(hours=24),
            discount_percentage=15,
        )
        count = deactivate_expired_deals_logic()
        assert count == 0
        p.refresh_from_db()
        assert p.deal_status == Product.DEAL_ACTIVE
        assert p.discount_percentage == 15

    def test_standard_deal_untouched(self, _make_product):
        p = _make_product(
            deal_status=Product.DEAL_STANDARD,
            deal_expires_at=timezone.now() - timedelta(hours=1),
        )
        count = deactivate_expired_deals_logic()
        assert count == 0
        p.refresh_from_db()
        assert p.deal_status == Product.DEAL_STANDARD

    def test_null_expiry_untouched(self, _make_product):
        p = _make_product(
            deal_status=Product.DEAL_ACTIVE,
            deal_expires_at=None,
            discount_percentage=10,
        )
        count = deactivate_expired_deals_logic()
        assert count == 0
        p.refresh_from_db()
        assert p.deal_status == Product.DEAL_ACTIVE

    def test_multiple_expired_all_deactivated(self, _make_product):
        expired_at = timezone.now() - timedelta(hours=2)
        _make_product(deal_status=Product.DEAL_ACTIVE, deal_expires_at=expired_at, discount_percentage=10)
        _make_product(deal_status=Product.DEAL_ACTIVE, deal_expires_at=expired_at, discount_percentage=30)
        _make_product(deal_status=Product.DEAL_STANDARD, deal_expires_at=expired_at)
        count = deactivate_expired_deals_logic()
        assert count == 2
