"""Unit tests for core Django models: constraints, defaults, __str__."""
from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from apps.core.models import (
    AdminAuditLog,
    Category,
    Favorite,
    PriceHistory,
    Product,
    ProductImage,
    User,
    UserProductAlert,
)


@pytest.fixture
def category(db):
    return Category.objects.create(name_ar="إلكترونيات", slug="electronics")


@pytest.fixture
def product(category):
    return Product.objects.create(
        category=category,
        platform="amazon",
        source_product_id="B012345678",
        source_url="https://amazon.sa/dp/B012345678",
        title_ar="منتج تجريبي",
        price_current=10000,
        image_url="https://example.com/img.jpg",
    )


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="testuser", email="test@example.com", password="Pass123!"
    )


# ---------- Category ----------
class TestCategoryModel:
    def test_str(self, category):
        assert str(category) == "إلكترونيات"

    def test_is_active_default(self, category):
        assert category.is_active is True

    def test_unique_name_ar(self, category):
        with pytest.raises(IntegrityError):
            Category.objects.create(name_ar="إلكترونيات", slug="electronics-2")

    def test_unique_slug(self, category):
        with pytest.raises(IntegrityError):
            Category.objects.create(name_ar="جوالات", slug="electronics")


# ---------- Product ----------
class TestProductModel:
    def test_default_deal_status(self, product):
        assert product.deal_status == Product.DEAL_STANDARD

    def test_default_currency(self, product):
        assert product.currency == "SAR"

    def test_unique_platform_source_product_id(self, product):
        with pytest.raises(IntegrityError):
            Product.objects.create(
                category=product.category,
                platform="amazon",
                source_product_id="B012345678",
                source_url="https://amazon.sa/dp/B012345678",
                title_ar="duplicate",
                price_current=5000,
                image_url="https://example.com/img2.jpg",
            )

    def test_different_platform_same_source_id_allowed(self, product):
        p2 = Product.objects.create(
            category=product.category,
            platform="noon",
            source_product_id="B012345678",
            source_url="https://noon.com/product/B012345678",
            title_ar="noon product",
            price_current=5000,
            image_url="https://example.com/img2.jpg",
        )
        assert p2.pk is not None

    def test_negative_price_current_rejected(self, category):
        p = Product(
            category=category,
            platform="amazon",
            source_product_id="NEG001",
            source_url="https://amazon.sa/dp/NEG001",
            title_ar="negative price",
            price_current=-1,
            image_url="https://example.com/img.jpg",
        )
        with pytest.raises(ValidationError):
            p.full_clean()

    def test_category_protect_on_delete(self, product):
        with pytest.raises(Exception):
            product.category.delete()


# ---------- ProductImage ----------
class TestProductImageModel:
    def test_unique_product_url(self, product):
        ProductImage.objects.create(
            product=product, url="https://example.com/g1.jpg", sort_order=0
        )
        with pytest.raises(IntegrityError):
            ProductImage.objects.create(
                product=product, url="https://example.com/g1.jpg", sort_order=1
            )


# ---------- User ----------
class TestUserModel:
    def test_username_field_is_email(self):
        assert User.USERNAME_FIELD == "email"

    def test_unique_email(self, user):
        with pytest.raises(IntegrityError):
            User.objects.create_user(
                username="other", email="test@example.com", password="Pass123!"
            )

    def test_authenticate_by_email(self, user):
        from django.contrib.auth import authenticate

        result = authenticate(email="test@example.com", password="Pass123!")
        assert result == user


# ---------- Favorite ----------
class TestFavoriteModel:
    def test_unique_user_product(self, user, product):
        Favorite.objects.create(user=user, product=product)
        with pytest.raises(IntegrityError):
            Favorite.objects.create(user=user, product=product)

    def test_cascade_on_user_delete(self, user, product):
        Favorite.objects.create(user=user, product=product)
        user.delete()
        assert Favorite.objects.count() == 0


# ---------- UserProductAlert ----------
class TestUserProductAlertModel:
    def test_unique_user_product(self, user, product):
        UserProductAlert.objects.create(user=user, product=product, target_price=5000)
        with pytest.raises(IntegrityError):
            UserProductAlert.objects.create(user=user, product=product, target_price=3000)

    def test_target_price_min_value(self, user, product):
        alert = UserProductAlert(user=user, product=product, target_price=0)
        with pytest.raises(ValidationError):
            alert.full_clean()


# ---------- PriceHistory ----------
class TestPriceHistoryModel:
    def test_cascade_on_product_delete(self, product):
        PriceHistory.objects.create(
            product=product, price_current=10000, deal_status="standard"
        )
        product.delete()
        assert PriceHistory.objects.count() == 0


# ---------- AdminAuditLog ----------
class TestAdminAuditLogModel:
    def test_create_with_user(self, user):
        log = AdminAuditLog.objects.create(
            actor=user,
            action="test",
            target_type="Product",
            target_id="1",
        )
        assert log.pk is not None

    def test_set_null_on_user_delete(self, user):
        log = AdminAuditLog.objects.create(
            actor=user,
            action="test",
            target_type="Product",
            target_id="1",
        )
        user.delete()
        log.refresh_from_db()
        assert log.actor is None
