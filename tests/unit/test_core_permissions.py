"""
T204 — Core permission tests: IsOwnerPermission, AllowAny.
"""

import pytest
from rest_framework.test import APIClient, APIRequestFactory
from rest_framework.views import APIView

from apps.core.permissions import IsOwnerPermission
from tests.factories import ProductFactory, UserFactory


@pytest.mark.django_db
class TestIsOwnerPermission:
    def test_owner_has_object_permission(self):
        user = UserFactory()
        factory = APIRequestFactory()
        request = factory.get("/")
        request.user = user

        class FakeObj:
            user_id = None

        obj = FakeObj()
        obj.user_id = user.id

        perm = IsOwnerPermission()
        assert perm.has_object_permission(request, None, obj) is True

    def test_non_owner_denied_object_permission(self):
        user1 = UserFactory()
        user2 = UserFactory()
        factory = APIRequestFactory()
        request = factory.get("/")
        request.user = user1

        class FakeObj:
            user_id = None

        obj = FakeObj()
        obj.user_id = user2.id

        perm = IsOwnerPermission()
        assert perm.has_object_permission(request, None, obj) is False


@pytest.mark.django_db
class TestAnonymousAccess:
    def test_product_list_anonymous_allowed(self):
        """Anonymous users can access product list (AllowAny)."""
        ProductFactory()
        client = APIClient()
        from django.urls import reverse

        url = reverse("product-list")
        response = client.get(url)
        assert response.status_code == 200

    def test_category_list_anonymous_allowed(self):
        """Anonymous users can access category list (AllowAny)."""
        from django.urls import reverse

        client = APIClient()
        url = reverse("category-list")
        response = client.get(url)
        assert response.status_code == 200

    def test_favorites_anonymous_rejected(self):
        """Anonymous users cannot access favorites (IsAuthenticated)."""
        from django.urls import reverse

        client = APIClient()
        url = reverse("favorite-list")
        response = client.get(url)
        assert response.status_code == 401

    def test_alerts_anonymous_rejected(self):
        """Anonymous users cannot access alerts (IsAuthenticated)."""
        from django.urls import reverse

        client = APIClient()
        url = reverse("alert-list")
        response = client.get(url)
        assert response.status_code == 401

    def test_favorites_authenticated_allowed(self):
        """Authenticated users can access their favorites."""
        from django.urls import reverse

        user = UserFactory()
        client = APIClient()
        client.force_authenticate(user=user)
        url = reverse("favorite-list")
        response = client.get(url)
        assert response.status_code == 200
