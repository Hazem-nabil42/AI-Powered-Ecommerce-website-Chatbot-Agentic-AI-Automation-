"""
T208 — Favorites API tests: create, list, delete, duplicate guard, auth check.
"""

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.core.models import Favorite
from tests.factories import (
    CategoryFactory,
    FavoriteFactory,
    ProductFactory,
    UserFactory,
)


@pytest.fixture
def user(db):
    return UserFactory()


@pytest.fixture
def product(db):
    cat = CategoryFactory()
    return ProductFactory(category=cat)


@pytest.fixture
def auth_client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
class TestFavoritesAPI:
    def test_list_favorites_authenticated(self, auth_client, user, product):
        FavoriteFactory(user=user, product=product)
        url = reverse("favorite-list")
        response = auth_client.get(url)
        assert response.status_code == 200
        assert len(response.json()["results"]) == 1

    def test_list_favorites_unauthenticated(self):
        client = APIClient()
        url = reverse("favorite-list")
        response = client.get(url)
        assert response.status_code == 401

    def test_create_favorite(self, auth_client, product):
        url = reverse("favorite-list")
        response = auth_client.post(url, {"product_id": product.pk})
        assert response.status_code == 201
        assert Favorite.objects.count() == 1

    def test_create_duplicate_favorite_returns_409(self, auth_client, user, product):
        FavoriteFactory(user=user, product=product)
        url = reverse("favorite-list")
        response = auth_client.post(url, {"product_id": product.pk})
        assert response.status_code == 409

    def test_create_favorite_nonexistent_product(self, auth_client):
        url = reverse("favorite-list")
        response = auth_client.post(url, {"product_id": 999999})
        assert response.status_code == 404

    def test_delete_favorite(self, auth_client, user, product):
        fav = FavoriteFactory(user=user, product=product)
        url = reverse("favorite-detail", kwargs={"pk": fav.pk})
        response = auth_client.delete(url)
        assert response.status_code == 204
        assert Favorite.objects.count() == 0

    def test_list_only_own_favorites(self, user, product):
        other_user = UserFactory()
        other_client = APIClient()
        other_client.force_authenticate(user=other_user)
        FavoriteFactory(user=user, product=product)

        url = reverse("favorite-list")
        response = other_client.get(url)
        assert response.json()["count"] == 0

    def test_list_is_paginated(self, auth_client, user):
        cat = CategoryFactory()
        for _ in range(3):
            p = ProductFactory(category=cat)
            FavoriteFactory(user=user, product=p)
        url = reverse("favorite-list")
        response = auth_client.get(url)
        data = response.json()
        assert "count" in data
        assert "results" in data
