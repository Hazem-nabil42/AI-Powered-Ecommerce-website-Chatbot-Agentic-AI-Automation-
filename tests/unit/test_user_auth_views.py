"""
T207 — Auth API view tests: register, login, token refresh.
"""

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from tests.factories import UserFactory


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
class TestRegisterView:
    def test_register_valid_user(self, api_client):
        url = reverse("register")
        response = api_client.post(
            url,
            {
                "email": "new@example.com",
                "username": "newuser",
                "password": "StrongPass123!",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "new@example.com"
        assert "tokens" in data

    def test_register_duplicate_email(self, api_client):
        UserFactory(email="exist@example.com", username="existing")
        url = reverse("register")
        response = api_client.post(
            url,
            {
                "email": "exist@example.com",
                "username": "newuser2",
                "password": "StrongPass123!",
            },
        )
        assert response.status_code == 400

    def test_register_weak_password_rejected(self, api_client):
        url = reverse("register")
        response = api_client.post(
            url,
            {
                "email": "weakpass@example.com",
                "username": "weakpassuser",
                "password": "123",
            },
        )
        assert response.status_code == 400
        assert "password" in response.json()

    def test_register_invalid_email(self, api_client):
        url = reverse("register")
        response = api_client.post(
            url,
            {
                "email": "not-an-email",
                "username": "user",
                "password": "StrongPass123!",
            },
        )
        assert response.status_code == 400

    def test_register_arabic_name(self, api_client):
        url = reverse("register")
        response = api_client.post(
            url,
            {
                "email": "arabic@example.com",
                "username": "محمد",
                "password": "StrongPass123!",
            },
        )
        assert response.status_code == 201


@pytest.mark.django_db
class TestLoginView:
    def test_login_valid_credentials(self, api_client):
        user = UserFactory(email="login@example.com")
        user.set_password("TestPass123!")
        user.save()
        url = reverse("token-obtain")
        response = api_client.post(
            url,
            {
                "email": "login@example.com",
                "password": "TestPass123!",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "access" in data
        assert "refresh" in data

    def test_login_invalid_credentials(self, api_client):
        UserFactory(email="fail@example.com")
        url = reverse("token-obtain")
        response = api_client.post(
            url,
            {
                "email": "fail@example.com",
                "password": "WrongPassword",
            },
        )
        assert response.status_code == 401

    def test_login_inactive_user(self, api_client):
        user = UserFactory(email="inactive@example.com", is_active=False)
        user.set_password("TestPass123!")
        user.save()
        url = reverse("token-obtain")
        response = api_client.post(
            url,
            {
                "email": "inactive@example.com",
                "password": "TestPass123!",
            },
        )
        assert response.status_code == 401

    def test_token_refresh(self, api_client):
        user = UserFactory(email="refresh@example.com")
        user.set_password("TestPass123!")
        user.save()
        login_url = reverse("token-obtain")
        login_resp = api_client.post(
            login_url,
            {
                "email": "refresh@example.com",
                "password": "TestPass123!",
            },
        )
        refresh_token = login_resp.json()["refresh"]
        refresh_url = reverse("token-refresh")
        response = api_client.post(refresh_url, {"refresh": refresh_token})
        assert response.status_code == 200
        assert "access" in response.json()
