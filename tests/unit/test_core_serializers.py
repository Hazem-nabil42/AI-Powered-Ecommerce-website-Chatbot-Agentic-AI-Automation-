"""Unit tests for core serializers: validation, token issuance, discount zeroing."""
from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from rest_framework.exceptions import ValidationError as DRFValidationError

from apps.core.models import Category, Favorite, Product, UserProductAlert
from apps.core.serializers import (
    AlertCreateSerializer,
    AlertSerializer,
    CategorySerializer,
    EmailTokenObtainSerializer,
    FavoriteCreateSerializer,
    ProductDetailSerializer,
    ProductListSerializer,
    UserRegistrationSerializer,
    issue_user_tokens,
)

User = get_user_model()


@pytest.fixture
def category(db):
    return Category.objects.create(name_ar="إلكترونيات", slug="electronics")


@pytest.fixture
def product(category):
    return Product.objects.create(
        category=category,
        platform="amazon",
        source_product_id="B001",
        source_url="https://amazon.sa/dp/B001",
        title_ar="منتج",
        price_current=10000,
        price_original=15000,
        discount_percentage=33,
        deal_status=Product.DEAL_ACTIVE,
        image_url="https://example.com/img.jpg",
    )


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="testuser", email="test@example.com", password="SecurePass123!"
    )


class TestIssueUserTokens:
    def test_returns_access_and_refresh(self, user):
        tokens = issue_user_tokens(user)
        assert "access" in tokens
        assert "refresh" in tokens
        assert isinstance(tokens["access"], str)
        assert isinstance(tokens["refresh"], str)


class TestCategorySerializer:
    def test_fields(self, category):
        data = CategorySerializer(category).data
        assert set(data.keys()) == {"id", "slug", "name_ar"}


class TestProductListSerializer:
    def test_active_deal_preserves_discount(self, product):
        data = ProductListSerializer(product).data
        assert data["discount_percentage"] == 33
        assert data["deal_status"] == "active_deal"

    def test_expired_deal_zeroes_discount(self, product):
        product.deal_status = Product.DEAL_EXPIRED
        product.save()
        data = ProductListSerializer(product).data
        assert data["discount_percentage"] == 0
        assert data["deal_status"] == "expired_deal"

    def test_standard_zeroes_discount(self, category):
        p = Product.objects.create(
            category=category,
            platform="amazon",
            source_product_id="B002",
            source_url="https://amazon.sa/dp/B002",
            title_ar="no deal",
            price_current=10000,
            price_original=10000,
            discount_percentage=5,
            deal_status=Product.DEAL_STANDARD,
            image_url="https://example.com/img.jpg",
        )
        data = ProductListSerializer(p).data
        assert data["discount_percentage"] == 0


class TestUserRegistrationSerializer:
    def test_weak_password_rejected(self, db):
        ser = UserRegistrationSerializer(
            data={"email": "new@example.com", "username": "newuser", "password": "123"}
        )
        assert ser.is_valid() is False
        assert "password" in ser.errors

    def test_valid_registration(self, db):
        ser = UserRegistrationSerializer(
            data={"email": "new@example.com", "username": "newuser", "password": "StrongPass123!"}
        )
        assert ser.is_valid()
        user_obj = ser.save()
        assert user_obj.email == "new@example.com"

    def test_to_representation_includes_tokens(self, db):
        ser = UserRegistrationSerializer(
            data={"email": "tok@example.com", "username": "tokuser", "password": "StrongPass123!"}
        )
        ser.is_valid(raise_exception=True)
        user_obj = ser.save()
        output = ser.to_representation(user_obj)
        assert "tokens" in output
        assert "password" not in output


class TestAlertCreateSerializer:
    def test_target_price_zero_rejected(self):
        ser = AlertCreateSerializer(data={"product_id": 1, "target_price": 0})
        assert ser.is_valid() is False
        assert "target_price" in ser.errors

    def test_target_price_positive_accepted(self):
        ser = AlertCreateSerializer(data={"product_id": 1, "target_price": 100})
        assert ser.is_valid()


class TestFavoriteCreateSerializer:
    def test_requires_product_id(self):
        ser = FavoriteCreateSerializer(data={})
        assert ser.is_valid() is False
        assert "product_id" in ser.errors

    def test_valid_product_id(self):
        ser = FavoriteCreateSerializer(data={"product_id": 42})
        assert ser.is_valid()
