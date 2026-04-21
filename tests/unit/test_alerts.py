"""
T209 — Price alerts API tests: create, list, delete, validation, uniqueness.
"""

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.core.models import UserProductAlert
from tests.factories import (
    CategoryFactory,
    PriceAlertFactory,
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
class TestPriceAlertsAPI:
    def test_list_alerts_authenticated(self, auth_client, user, product):
        PriceAlertFactory(user=user, product=product, target_price=15000)
        url = reverse("alert-list")
        response = auth_client.get(url)
        assert response.status_code == 200
        assert len(response.json()["results"]) == 1

    def test_list_alerts_unauthenticated(self):
        client = APIClient()
        url = reverse("alert-list")
        response = client.get(url)
        assert response.status_code == 401

    def test_create_alert(self, auth_client, product):
        url = reverse("alert-list")
        response = auth_client.post(
            url,
            {
                "product_id": product.pk,
                "target_price": 15000,
            },
        )
        assert response.status_code == 201
        assert UserProductAlert.objects.count() == 1

    def test_create_alert_zero_price_rejected(self, auth_client, product):
        url = reverse("alert-list")
        response = auth_client.post(
            url,
            {
                "product_id": product.pk,
                "target_price": 0,
            },
        )
        assert response.status_code == 400
        assert "target_price" in response.json()

    def test_create_duplicate_alert_returns_409(self, auth_client, user, product):
        PriceAlertFactory(user=user, product=product)
        url = reverse("alert-list")
        response = auth_client.post(
            url,
            {
                "product_id": product.pk,
                "target_price": 10000,
            },
        )
        assert response.status_code == 409

    def test_create_alert_nonexistent_product(self, auth_client):
        url = reverse("alert-list")
        response = auth_client.post(
            url,
            {
                "product_id": 999999,
                "target_price": 10000,
            },
        )
        assert response.status_code == 404

    def test_delete_alert(self, auth_client, user, product):
        alert = PriceAlertFactory(user=user, product=product)
        url = reverse("alert-detail", kwargs={"pk": alert.pk})
        response = auth_client.delete(url)
        assert response.status_code == 204
        assert UserProductAlert.objects.count() == 0

    def test_list_only_own_alerts(self, user, product):
        other_user = UserFactory()
        other_client = APIClient()
        other_client.force_authenticate(user=other_user)
        PriceAlertFactory(user=user, product=product)

        url = reverse("alert-list")
        response = other_client.get(url)
        assert response.json()["count"] == 0

    def test_alert_has_is_active_field(self, auth_client, user, product):
        PriceAlertFactory(user=user, product=product, is_active=True)
        url = reverse("alert-list")
        response = auth_client.get(url)
        item = response.json()["results"][0]
        assert "is_active" in item
