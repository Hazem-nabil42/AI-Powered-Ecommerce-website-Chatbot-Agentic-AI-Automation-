"""Contract tests for authentication APIs (US3)."""

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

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


# T037: POST /api/v1/auth/register/
class TestRegister:
    def test_register_success(self, api_client, db):
        resp = api_client.post(
            "/api/v1/auth/register/",
            {"email": "new@example.com", "username": "newuser", "password": "StrongPass123!"},
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["email"] == "new@example.com"
        assert resp.data["username"] == "newuser"
        assert "tokens" in resp.data
        assert "access" in resp.data["tokens"]
        assert "refresh" in resp.data["tokens"]
        assert "password" not in resp.data

    def test_register_duplicate_email(self, api_client, user):
        resp = api_client.post(
            "/api/v1/auth/register/",
            {"email": "test@example.com", "username": "another", "password": "StrongPass123!"},
            format="json",
        )
        assert resp.status_code == 400
        assert "email" in resp.data

    def test_register_weak_password(self, api_client, db):
        resp = api_client.post(
            "/api/v1/auth/register/",
            {"email": "weak@example.com", "username": "weakuser", "password": "123"},
            format="json",
        )
        assert resp.status_code == 400
        assert "password" in resp.data


# T038: POST /api/v1/auth/token/
class TestTokenObtain:
    def test_token_obtain_success(self, api_client, user):
        resp = api_client.post(
            "/api/v1/auth/token/",
            {"email": "test@example.com", "password": "SecurePass123!"},
            format="json",
        )
        assert resp.status_code == 200
        assert "access" in resp.data
        assert "refresh" in resp.data

    def test_token_obtain_wrong_credentials(self, api_client, user):
        resp = api_client.post(
            "/api/v1/auth/token/",
            {"email": "test@example.com", "password": "WrongPass!"},
            format="json",
        )
        assert resp.status_code == 401


# T039: POST /api/v1/auth/token/refresh/
class TestTokenRefresh:
    def test_token_refresh_success(self, api_client, user):
        token_resp = api_client.post(
            "/api/v1/auth/token/",
            {"email": "test@example.com", "password": "SecurePass123!"},
            format="json",
        )
        refresh_token = token_resp.data["refresh"]
        resp = api_client.post(
            "/api/v1/auth/token/refresh/",
            {"refresh": refresh_token},
            format="json",
        )
        assert resp.status_code == 200
        assert "access" in resp.data

    def test_token_refresh_invalid(self, api_client, db):
        resp = api_client.post(
            "/api/v1/auth/token/refresh/",
            {"refresh": "invalidtoken"},
            format="json",
        )
        assert resp.status_code == 401
