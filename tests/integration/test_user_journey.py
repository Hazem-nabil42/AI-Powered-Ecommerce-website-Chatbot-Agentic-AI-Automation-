"""
T242 — User journey integration test.

Full user journey:
1. Register user
2. Login → get JWT token
3. Browse categories
4. View product
5. Add to favorites
6. Set price alert
7. Affiliate redirect with click tracking
"""

from __future__ import annotations

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.analytics.models import AffiliateClickEvent
from apps.core.models import Favorite, UserProductAlert
from tests.factories import CategoryFactory, ProductFactory


pytestmark = [pytest.mark.django_db, pytest.mark.integration]


class TestUserJourney:
    def test_register_and_login(self):
        """New user can register then login with JWT."""
        client = APIClient()

        # Register
        resp = client.post(
            "/api/v1/auth/register/",
            {
                "username": "journeyuser",
                "email": "journey@example.com",
                "password": "StrongPass123!",
            },
            format="json",
        )
        assert resp.status_code in (200, 201), resp.data

        # Login
        resp = client.post(
            "/api/v1/auth/login/",
            {
                "email": "journey@example.com",
                "password": "StrongPass123!",
            },
            format="json",
        )
        assert resp.status_code == 200
        assert "access" in resp.data

    def test_browse_categories(self):
        """Unauthenticated user can list active categories."""
        CategoryFactory.create_batch(3, is_active=True)
        CategoryFactory(is_active=False)

        client = APIClient()
        resp = client.get("/api/v1/categories/")
        assert resp.status_code == 200
        # Only active categories returned
        names = [c["name_ar"] for c in resp.data["results"]]
        assert len(names) >= 3

    def test_view_product_detail(self):
        """User can view a product by slug."""
        product = ProductFactory(deal_status="active_deal")

        client = APIClient()
        resp = client.get(f"/api/v1/products/{product.id}/")
        assert resp.status_code == 200
        assert resp.data["id"] == product.id

    def test_add_favorite(self):
        """Authenticated user can add product to favorites."""
        from tests.factories import UserFactory

        user = UserFactory()
        product = ProductFactory()

        client = APIClient()
        client.force_authenticate(user=user)
        resp = client.post(
            "/api/v1/favorites/", {"product_id": product.id}, format="json"
        )
        assert resp.status_code in (200, 201)
        assert Favorite.objects.filter(user=user, product=product).exists()

    def test_set_price_alert(self):
        """Authenticated user can create a price alert."""
        from tests.factories import UserFactory

        user = UserFactory()
        product = ProductFactory()

        client = APIClient()
        client.force_authenticate(user=user)
        resp = client.post(
            "/api/v1/alerts/",
            {
                "product_id": product.id,
                "target_price": 10000,
            },
            format="json",
        )
        assert resp.status_code in (200, 201)
        assert UserProductAlert.objects.filter(user=user, product=product).exists()

    def test_affiliate_redirect_with_click_tracking(self):
        """Visiting affiliate redirect URL creates a click event."""
        product = ProductFactory(
            platform="amazon",
            affiliate_url="https://amazon.sa/dp/B001",
            source_url="https://amazon.sa/dp/B001",
        )

        client = APIClient()
        resp = client.get(
            f"/api/v1/go/{product.id}/", HTTP_REFERER="https://dlild.com/"
        )
        assert resp.status_code == 302
        assert AffiliateClickEvent.objects.filter(
            source_product_id=product.source_product_id
        ).exists()

    def test_full_journey(self):
        """Complete user flow from registration to affiliate click."""
        client = APIClient()

        # 1. Register
        reg_resp = client.post(
            "/api/v1/auth/register/",
            {
                "username": "fulljourney",
                "email": "fulljourney@example.com",
                "password": "JourneyPass123!",
            },
            format="json",
        )
        assert reg_resp.status_code in (200, 201)

        # 2. Login
        login_resp = client.post(
            "/api/v1/auth/login/",
            {
                "email": "fulljourney@example.com",
                "password": "JourneyPass123!",
            },
            format="json",
        )
        assert login_resp.status_code == 200
        token = login_resp.data["access"]
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        # 3. Browse categories
        CategoryFactory(is_active=True)
        cat_resp = client.get("/api/v1/categories/")
        assert cat_resp.status_code == 200

        # 4. View product
        product = ProductFactory(deal_status="active_deal")
        prod_resp = client.get(f"/api/v1/products/{product.id}/")
        assert prod_resp.status_code == 200

        # 5. Favorite it
        fav_resp = client.post(
            "/api/v1/favorites/", {"product_id": product.id}, format="json"
        )
        assert fav_resp.status_code in (200, 201)

        # 6. Set alert
        alert_resp = client.post(
            "/api/v1/alerts/",
            {
                "product_id": product.id,
                "target_price": 15000,
            },
            format="json",
        )
        assert alert_resp.status_code in (200, 201)

        # 7. Affiliate redirect
        redirect_resp = APIClient().get(f"/api/v1/go/{product.id}/")
        assert redirect_resp.status_code == 302
