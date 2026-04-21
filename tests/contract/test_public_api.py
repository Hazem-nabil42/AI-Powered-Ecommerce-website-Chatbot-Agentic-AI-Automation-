"""Contract tests for public catalog API endpoints (US1)."""

import pytest
from django.db import connection
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core.models import Category, PriceHistory, Product, ProductImage

requires_postgres = pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="Full-text search requires PostgreSQL",
)


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def category(db):
    return Category.objects.create(name_ar="إلكترونيات", slug="electronics", is_active=True)


@pytest.fixture
def inactive_category(db):
    return Category.objects.create(name_ar="أخرى", slug="other", is_active=False)


@pytest.fixture
def product(db, category):
    return Product.objects.create(
        category=category,
        platform="amazon",
        source_product_id="B001",
        source_url="https://amazon.sa/dp/B001",
        title_ar="آيفون ١٥ برو ماكس",
        title_en="iPhone 15 Pro Max",
        description_ar="هاتف ذكي من أبل",
        brand="Apple",
        currency="SAR",
        price_current=499900,
        price_original=599900,
        discount_percentage=17,
        deal_status=Product.DEAL_ACTIVE,
        deal_expires_at=timezone.now() + timezone.timedelta(days=7),
        rating_value=4.7,
        rating_count=234,
        image_url="https://images.example.com/hero.jpg",
        image_alt_text="آيفون ١٥ برو ماكس",
        slug="iphone-15-pro-max",
    )


@pytest.fixture
def expired_deal_product(db, category):
    return Product.objects.create(
        category=category,
        platform="amazon",
        source_product_id="B002",
        source_url="https://amazon.sa/dp/B002",
        title_ar="سماعة لاسلكية",
        title_en="Wireless Headphones",
        currency="SAR",
        price_current=19900,
        price_original=29900,
        discount_percentage=33,
        deal_status=Product.DEAL_EXPIRED,
        image_url="https://images.example.com/headphones.jpg",
        slug="wireless-headphones",
    )


@pytest.fixture
def price_history_entries(db, product):
    now = timezone.now()
    return [
        PriceHistory.objects.create(
            product=product,
            price_current=499900,
            price_original=599900,
            discount_percentage=17,
            deal_status=Product.DEAL_ACTIVE,
        ),
        PriceHistory.objects.create(
            product=product,
            price_current=549900,
            price_original=599900,
            discount_percentage=8,
            deal_status=Product.DEAL_ACTIVE,
        ),
    ]


@pytest.fixture
def product_images(db, product):
    return [
        ProductImage.objects.create(
            product=product,
            url="https://images.example.com/g1.jpg",
            alt_text="Front view",
            sort_order=0,
        ),
        ProductImage.objects.create(
            product=product,
            url="https://images.example.com/g2.jpg",
            alt_text="Side view",
            sort_order=1,
        ),
    ]


# T024: GET /api/v1/categories/
class TestCategoryList:
    def test_list_active_categories(self, api_client, category, inactive_category):
        resp = api_client.get("/api/v1/categories/")
        assert resp.status_code == 200
        slugs = [c["slug"] for c in resp.data["results"]]
        assert "electronics" in slugs
        assert "other" not in slugs

    def test_category_fields(self, api_client, category):
        resp = api_client.get("/api/v1/categories/")
        cat = resp.data["results"][0]
        assert set(cat.keys()) == {"id", "slug", "name_ar"}
        assert cat["slug"] == "electronics"
        assert cat["name_ar"] == "إلكترونيات"


# T025: GET /api/v1/products/
class TestProductList:
    def test_list_products(self, api_client, product):
        resp = api_client.get("/api/v1/products/")
        assert resp.status_code == 200
        assert resp.data["count"] == 1
        assert len(resp.data["results"]) == 1

    def test_product_list_fields(self, api_client, product):
        resp = api_client.get("/api/v1/products/")
        p = resp.data["results"][0]
        expected_fields = {
            "id", "slug", "title_ar", "category", "platform",
            "price_current", "price_original", "discount_percentage",
            "deal_status", "image_url", "image_alt_text", "currency",
        }
        assert set(p.keys()) == expected_fields

    def test_filter_by_category(self, api_client, product):
        resp = api_client.get("/api/v1/products/?category=electronics")
        assert resp.status_code == 200
        assert resp.data["count"] == 1

        resp = api_client.get("/api/v1/products/?category=nonexistent")
        assert resp.status_code == 200
        assert resp.data["count"] == 0

    def test_pagination(self, api_client, product):
        resp = api_client.get("/api/v1/products/?page=1&page_size=1")
        assert resp.status_code == 200
        assert "next" in resp.data
        assert "previous" in resp.data
        assert "count" in resp.data
        assert "results" in resp.data


# T026: GET /api/v1/products/{id}/
class TestProductDetail:
    def test_product_detail(self, api_client, product, price_history_entries, product_images):
        resp = api_client.get(f"/api/v1/products/{product.id}/")
        assert resp.status_code == 200
        data = resp.data
        assert data["id"] == product.id
        assert data["title_ar"] == "آيفون ١٥ برو ماكس"
        assert data["title_en"] == "iPhone 15 Pro Max"
        assert data["description_ar"] == "هاتف ذكي من أبل"
        assert data["brand"] == "Apple"
        assert data["rating_value"] == 4.7
        assert data["rating_count"] == 234
        assert "price_history" in data
        assert len(data["price_history"]) == 2
        assert "images" in data
        assert len(data["images"]) == 2

    def test_product_detail_not_found(self, api_client, db):
        resp = api_client.get("/api/v1/products/99999/")
        assert resp.status_code == 404

    def test_product_detail_has_extra_fields(self, api_client, product):
        resp = api_client.get(f"/api/v1/products/{product.id}/")
        data = resp.data
        extra_fields = {"title_en", "description_ar", "brand", "deal_expires_at",
                        "rating_value", "rating_count", "price_history", "images"}
        for field in extra_fields:
            assert field in data


# T027: GET /api/v1/products/search/?q=
class TestProductSearch:
    @requires_postgres
    def test_search_returns_results(self, api_client, product):
        resp = api_client.get("/api/v1/products/search/?q=آيفون")
        assert resp.status_code == 200
        assert resp.data["count"] >= 1

    def test_search_empty_query(self, api_client, product):
        resp = api_client.get("/api/v1/products/search/?q=")
        assert resp.status_code == 200
        assert resp.data["count"] == 0
        assert resp.data["results"] == []

    @requires_postgres
    def test_search_no_results(self, api_client, product):
        resp = api_client.get("/api/v1/products/search/?q=xyznonexistent")
        assert resp.status_code == 200
        assert resp.data["count"] == 0


# T028: Deal badge logic
class TestDealBadgeLogic:
    def test_expired_deal_shows_zero_discount(self, api_client, expired_deal_product):
        resp = api_client.get(f"/api/v1/products/{expired_deal_product.id}/")
        assert resp.status_code == 200
        assert resp.data["deal_status"] == "expired_deal"
        assert resp.data["discount_percentage"] == 0

    def test_active_deal_shows_discount(self, api_client, product):
        resp = api_client.get(f"/api/v1/products/{product.id}/")
        assert resp.status_code == 200
        assert resp.data["deal_status"] == "active_deal"
        assert resp.data["discount_percentage"] == 17
