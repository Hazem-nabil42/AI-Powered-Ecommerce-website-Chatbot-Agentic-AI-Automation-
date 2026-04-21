"""Contract tests for affiliate redirect & click tracking (US2)."""

import pytest
from rest_framework.test import APIClient

from apps.analytics.models import AffiliateClickEvent, AffiliatePlatformSettings
from apps.core.models import Category, Product


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def category(db):
    return Category.objects.create(name_ar="إلكترونيات", slug="electronics", is_active=True)


@pytest.fixture
def product(db, category):
    return Product.objects.create(
        category=category,
        platform="amazon",
        source_product_id="B001",
        source_url="https://amazon.sa/dp/B001",
        title_ar="آيفون ١٥ برو ماكس",
        currency="SAR",
        price_current=499900,
        image_url="https://images.example.com/hero.jpg",
    )


@pytest.fixture
def affiliate_settings(db):
    return AffiliatePlatformSettings.objects.create(
        platform="amazon",
        affiliate_tag="ahmed-21",
        is_active=True,
    )


class TestAffiliateRedirect:
    def test_redirect_with_affiliate_tag(self, api_client, product, affiliate_settings):
        resp = api_client.get(f"/go/{product.id}/")
        assert resp.status_code == 302
        assert "tag=ahmed-21" in resp.url

    def test_redirect_without_affiliate_settings(self, api_client, product):
        resp = api_client.get(f"/go/{product.id}/")
        assert resp.status_code == 302
        assert resp.url == product.source_url

    def test_redirect_product_not_found(self, api_client, db):
        resp = api_client.get("/go/99999/")
        assert resp.status_code == 404


class TestAffiliateClickEventCreation:
    def test_click_event_created_on_redirect(self, api_client, product, affiliate_settings):
        assert AffiliateClickEvent.objects.count() == 0
        api_client.get(f"/go/{product.id}/")
        assert AffiliateClickEvent.objects.count() == 1
        event = AffiliateClickEvent.objects.first()
        assert event.platform == "amazon"
        assert event.source_product_id == "B001"
        assert event.affiliate_tag == "ahmed-21"

    def test_click_event_created_without_affiliate_settings(self, api_client, product):
        api_client.get(f"/go/{product.id}/")
        assert AffiliateClickEvent.objects.count() == 1
        event = AffiliateClickEvent.objects.first()
        assert event.affiliate_tag == ""
