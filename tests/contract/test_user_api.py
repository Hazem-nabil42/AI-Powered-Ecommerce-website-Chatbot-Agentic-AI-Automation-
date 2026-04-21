"""Contract tests for favorites and alerts CRUD (US4)."""

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.core.models import Category, Favorite, Product, UserProductAlert

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="testuser",
        email="test@example.com",
        password="SecurePass123!",
    )


@pytest.fixture
def other_user(db):
    return User.objects.create_user(
        username="otheruser",
        email="other@example.com",
        password="SecurePass123!",
    )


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
        deal_status=Product.DEAL_ACTIVE,
    )


# T046: Favorites CRUD
class TestFavorites:
    def test_list_favorites_empty(self, api_client, user):
        api_client.force_authenticate(user=user)
        resp = api_client.get("/api/v1/me/favorites/")
        assert resp.status_code == 200
        assert resp.data["count"] == 0

    def test_create_favorite(self, api_client, user, product):
        api_client.force_authenticate(user=user)
        resp = api_client.post(
            "/api/v1/me/favorites/",
            {"product_id": product.id},
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["product"]["id"] == product.id

    def test_list_favorites_after_create(self, api_client, user, product):
        api_client.force_authenticate(user=user)
        Favorite.objects.create(user=user, product=product)
        resp = api_client.get("/api/v1/me/favorites/")
        assert resp.status_code == 200
        assert resp.data["count"] == 1

    def test_delete_favorite(self, api_client, user, product):
        api_client.force_authenticate(user=user)
        fav = Favorite.objects.create(user=user, product=product)
        resp = api_client.delete(f"/api/v1/me/favorites/{fav.id}/")
        assert resp.status_code == 204
        assert Favorite.objects.count() == 0

    def test_duplicate_favorite_returns_409(self, api_client, user, product):
        api_client.force_authenticate(user=user)
        Favorite.objects.create(user=user, product=product)
        resp = api_client.post(
            "/api/v1/me/favorites/",
            {"product_id": product.id},
            format="json",
        )
        assert resp.status_code == 409

    def test_other_user_favorites_hidden(self, api_client, user, other_user, product):
        Favorite.objects.create(user=other_user, product=product)
        api_client.force_authenticate(user=user)
        resp = api_client.get("/api/v1/me/favorites/")
        assert resp.data["count"] == 0

    def test_create_favorite_product_not_found(self, api_client, user):
        api_client.force_authenticate(user=user)
        resp = api_client.post(
            "/api/v1/me/favorites/",
            {"product_id": 99999},
            format="json",
        )
        assert resp.status_code == 404


# T047: Alerts CRUD
class TestAlerts:
    def test_list_alerts_empty(self, api_client, user):
        api_client.force_authenticate(user=user)
        resp = api_client.get("/api/v1/me/alerts/")
        assert resp.status_code == 200
        assert resp.data["count"] == 0

    def test_create_alert(self, api_client, user, product):
        api_client.force_authenticate(user=user)
        resp = api_client.post(
            "/api/v1/me/alerts/",
            {"product_id": product.id, "target_price": 450000},
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["target_price"] == 450000
        assert resp.data["product"]["id"] == product.id

    def test_create_alert_zero_target_price(self, api_client, user, product):
        api_client.force_authenticate(user=user)
        resp = api_client.post(
            "/api/v1/me/alerts/",
            {"product_id": product.id, "target_price": 0},
            format="json",
        )
        assert resp.status_code == 400

    def test_delete_alert(self, api_client, user, product):
        api_client.force_authenticate(user=user)
        alert = UserProductAlert.objects.create(
            user=user, product=product, target_price=450000
        )
        resp = api_client.delete(f"/api/v1/me/alerts/{alert.id}/")
        assert resp.status_code == 204
        assert UserProductAlert.objects.count() == 0

    def test_other_user_alerts_hidden(self, api_client, user, other_user, product):
        UserProductAlert.objects.create(
            user=other_user, product=product, target_price=450000
        )
        api_client.force_authenticate(user=user)
        resp = api_client.get("/api/v1/me/alerts/")
        assert resp.data["count"] == 0

    def test_create_alert_product_not_found(self, api_client, user):
        api_client.force_authenticate(user=user)
        resp = api_client.post(
            "/api/v1/me/alerts/",
            {"product_id": 99999, "target_price": 450000},
            format="json",
        )
        assert resp.status_code == 404


# T048: Unauthenticated access
class TestUnauthenticatedAccess:
    def test_favorites_requires_auth(self, api_client, db):
        resp = api_client.get("/api/v1/me/favorites/")
        assert resp.status_code == 401

    def test_alerts_requires_auth(self, api_client, db):
        resp = api_client.get("/api/v1/me/alerts/")
        assert resp.status_code == 401
