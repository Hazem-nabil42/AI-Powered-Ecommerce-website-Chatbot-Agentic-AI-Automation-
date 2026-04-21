"""
T232 — Affiliate redirect view tests.

Tests for AffiliateRedirectView (GET /api/v1/go/<product_id>/):
- Redirects to affiliate_url for Amazon products with no settings
- Appends affiliate tag from AffiliatePlatformSettings when active
- Uses source_url for Noon products (no affiliate tag injection)
- Creates AffiliateClickEvent on every redirect
- Returns 404 for non-existent product
- Records referrer from HTTP_REFERER header
- Noon uses template if NOON_AFFILIATE_TEMPLATE env var set
"""

from __future__ import annotations

import os
from unittest.mock import patch

import pytest
from rest_framework.test import APIClient

from apps.analytics.models import AffiliateClickEvent
from apps.core.models import Product
from tests.factories import AffiliatePlatformSettingsFactory, ProductFactory


pytestmark = pytest.mark.django_db


class TestAffiliateRedirectView:
    base_url = "/go/"

    def _url(self, product_id):
        return f"{self.base_url}{product_id}/"

    def test_redirects_to_affiliate_url(self):
        product = ProductFactory(
            platform="amazon",
            affiliate_url="https://amazon.sa/dp/B001?tag=existingtag",
            source_url="https://amazon.sa/dp/B001",
        )
        client = APIClient()
        resp = client.get(self._url(product.id))
        assert resp.status_code == 302

    def test_404_for_nonexistent_product(self):
        client = APIClient()
        resp = client.get(self._url(99999))
        assert resp.status_code == 404

    def test_creates_affiliate_click_event(self):
        product = ProductFactory(
            platform="amazon",
            affiliate_url="https://amazon.sa/dp/B001",
            source_url="https://amazon.sa/dp/B001",
        )
        client = APIClient()
        client.get(self._url(product.id))
        assert AffiliateClickEvent.objects.filter(
            platform="amazon",
            source_product_id=product.source_product_id,
        ).exists()

    def test_appends_affiliate_tag_from_settings(self):
        AffiliatePlatformSettingsFactory(
            platform="amazon", affiliate_tag="myshop-20", is_active=True
        )
        product = ProductFactory(
            platform="amazon",
            affiliate_url="https://amazon.sa/dp/B001",
            source_url="https://amazon.sa/dp/B001",
        )
        client = APIClient()
        resp = client.get(self._url(product.id))
        assert resp.status_code == 302
        assert "myshop-20" in resp["Location"]

    def test_no_tag_injection_when_settings_inactive(self):
        AffiliatePlatformSettingsFactory(
            platform="amazon", affiliate_tag="myshop-20", is_active=False
        )
        product = ProductFactory(
            platform="amazon",
            affiliate_url="https://amazon.sa/dp/B002",
            source_url="https://amazon.sa/dp/B002",
        )
        client = APIClient()
        resp = client.get(self._url(product.id))
        assert resp.status_code == 302
        # Tag should NOT be in URL since settings are inactive
        assert "myshop-20" not in resp["Location"]

    def test_noon_uses_source_url(self):
        product = ProductFactory(
            platform="noon",
            source_url="https://www.noon.com/product/12345",
            affiliate_url=None,
        )
        client = APIClient()
        with patch.dict(os.environ, {}, clear=False):
            # No NOON_AFFILIATE_TEMPLATE set
            resp = client.get(self._url(product.id))
        assert resp.status_code == 302
        assert "noon.com" in resp["Location"]

    def test_noon_uses_affiliate_template_when_set(self):
        product = ProductFactory(
            platform="noon",
            source_url="https://www.noon.com/product/12345",
            affiliate_url=None,
        )
        template = "https://affiliate.example.com/redirect?url={url}"
        client = APIClient()
        with patch.dict(os.environ, {"NOON_AFFILIATE_TEMPLATE": template}):
            resp = client.get(self._url(product.id))
        assert resp.status_code == 302
        assert "affiliate.example.com" in resp["Location"]

    def test_records_referrer(self):
        product = ProductFactory(
            platform="amazon",
            affiliate_url="https://amazon.sa/dp/B003",
            source_url="https://amazon.sa/dp/B003",
        )
        client = APIClient()
        client.get(self._url(product.id), HTTP_REFERER="https://dlild.com/products/")
        event = AffiliateClickEvent.objects.get(
            source_product_id=product.source_product_id
        )
        assert event.referrer == "https://dlild.com/products/"

    def test_click_event_records_platform(self):
        product = ProductFactory(
            platform="amazon",
            affiliate_url="https://amazon.sa/dp/B004",
            source_url="https://amazon.sa/dp/B004",
        )
        client = APIClient()
        client.get(self._url(product.id))
        event = AffiliateClickEvent.objects.get(
            source_product_id=product.source_product_id
        )
        assert event.platform == "amazon"

    def test_multiple_redirects_create_multiple_events(self):
        product = ProductFactory(
            platform="amazon",
            affiliate_url="https://amazon.sa/dp/B005",
            source_url="https://amazon.sa/dp/B005",
        )
        client = APIClient()
        client.get(self._url(product.id))
        client.get(self._url(product.id))
        assert (
            AffiliateClickEvent.objects.filter(
                source_product_id=product.source_product_id
            ).count()
            == 2
        )
