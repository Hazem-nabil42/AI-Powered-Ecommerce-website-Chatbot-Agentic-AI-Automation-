"""
T238 — Deal lifecycle integration test.

Integration test verifying:
1. Active deal product created correctly
2. Time advanced past deal_expires_at
3. deactivate_expired_deals_logic() marks product expired
4. Product still exists post-expiry
5. discount_percentage preserved in price history
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone
from freezegun import freeze_time

from apps.core.models import Product
from apps.scraper.services.deal_lifecycle import deactivate_expired_deals_logic
from tests.factories import PriceHistoryFactory, ProductFactory


pytestmark = [pytest.mark.django_db, pytest.mark.integration]


class TestDealLifecycleIntegration:
    def test_expired_deal_marked_inactive(self):
        """Create an active deal with past expiry → run logic → verify expired."""
        past = timezone.now() - timedelta(hours=2)
        product = ProductFactory(
            deal_status=Product.DEAL_ACTIVE,
            deal_expires_at=past,
            discount_percentage=40,
        )

        count = deactivate_expired_deals_logic()

        product.refresh_from_db()
        assert product.deal_status == Product.DEAL_EXPIRED
        assert count >= 1

    def test_future_deal_not_expired(self):
        """Active deal with future expiry should remain active."""
        future = timezone.now() + timedelta(hours=24)
        product = ProductFactory(
            deal_status=Product.DEAL_ACTIVE,
            deal_expires_at=future,
        )

        deactivate_expired_deals_logic()

        product.refresh_from_db()
        assert product.deal_status == Product.DEAL_ACTIVE

    def test_product_still_exists_after_expiry(self):
        """Expired deals are NOT deleted — they remain in DB."""
        past = timezone.now() - timedelta(hours=1)
        product = ProductFactory(
            deal_status=Product.DEAL_ACTIVE,
            deal_expires_at=past,
        )

        deactivate_expired_deals_logic()

        assert Product.objects.filter(pk=product.pk).exists()

    def test_discount_percentage_reset_to_zero_after_expiry(self):
        """discount_percentage is reset to 0 by the expiry logic."""
        past = timezone.now() - timedelta(hours=1)
        product = ProductFactory(
            deal_status=Product.DEAL_ACTIVE,
            deal_expires_at=past,
            discount_percentage=35,
        )

        deactivate_expired_deals_logic()

        product.refresh_from_db()
        assert product.discount_percentage == 0

    def test_price_history_discount_preserved_independently(self):
        """Price history snapshot retains its own discount value (not affected by expiry)."""
        past = timezone.now() - timedelta(hours=1)
        product = ProductFactory(
            deal_status=Product.DEAL_ACTIVE,
            deal_expires_at=past,
            discount_percentage=50,
        )
        ph = PriceHistoryFactory(product=product, discount_percentage=50)

        deactivate_expired_deals_logic()

        # Price history is a separate table — not modified by deal expiry
        ph.refresh_from_db()
        assert ph.discount_percentage == 50

    def test_multiple_expired_deals_all_marked(self):
        """Batch expiry should mark all expired products."""
        past = timezone.now() - timedelta(hours=3)
        products = [
            ProductFactory(deal_status=Product.DEAL_ACTIVE, deal_expires_at=past)
            for _ in range(5)
        ]

        count = deactivate_expired_deals_logic()

        assert count >= 5
        for p in products:
            p.refresh_from_db()
            assert p.deal_status == Product.DEAL_EXPIRED

    def test_no_expiry_date_active_deal_untouched(self):
        """Active deals without expiry date are not expired."""
        product = ProductFactory(
            deal_status=Product.DEAL_ACTIVE,
            deal_expires_at=None,
        )

        deactivate_expired_deals_logic()

        product.refresh_from_db()
        # Should not be expired (no expiry date set)
        assert product.deal_status == Product.DEAL_ACTIVE
