"""Unit tests for core miscellaneous: permissions, filters, pagination, logging, exceptions, seed_categories."""
from __future__ import annotations

import logging

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import RequestFactory

from apps.core.constants import ARABIC_CATEGORIES
from apps.core.exceptions import (
    BlockDetectedError,
    CollectionError,
    NormalizationError,
    ParseError,
    ScraperError,
    TaxonomyMappingError,
    ValidationError,
)
from apps.core.filters import ProductFilterSet
from apps.core.logging import ContextDefaultsFilter
from apps.core.models import Category, Product
from apps.core.pagination import StandardPagination
from apps.core.permissions import IsOwnerPermission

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
        image_url="https://example.com/img.jpg",
    )


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="testuser", email="test@example.com", password="Pass123!"
    )


# ---------- IsOwnerPermission ----------
class TestIsOwnerPermission:
    def test_owner_allowed(self, user):
        perm = IsOwnerPermission()
        request = RequestFactory().get("/")
        request.user = user
        obj = type("Obj", (), {"user_id": user.id})()
        assert perm.has_object_permission(request, None, obj) is True

    def test_non_owner_denied(self, user):
        perm = IsOwnerPermission()
        request = RequestFactory().get("/")
        request.user = user
        obj = type("Obj", (), {"user_id": user.id + 999})()
        assert perm.has_object_permission(request, None, obj) is False


# ---------- ProductFilterSet ----------
class TestProductFilterSet:
    def test_filter_by_category_slug(self, product, category):
        qs = Product.objects.all()
        filterset = ProductFilterSet(data={"category": "electronics"}, queryset=qs)
        assert filterset.is_valid()
        assert product in filterset.qs

    def test_filter_excludes_other_categories(self, product, category):
        other = Category.objects.create(name_ar="جوالات", slug="phones")
        p2 = Product.objects.create(
            category=other,
            platform="amazon",
            source_product_id="B002",
            source_url="https://amazon.sa/dp/B002",
            title_ar="جوال",
            price_current=5000,
            image_url="https://example.com/img2.jpg",
        )
        filterset = ProductFilterSet(data={"category": "electronics"}, queryset=Product.objects.all())
        assert product in filterset.qs
        assert p2 not in filterset.qs


# ---------- StandardPagination ----------
class TestStandardPagination:
    def test_defaults(self):
        paginator = StandardPagination()
        assert paginator.page_size == 20
        assert paginator.max_page_size == 100


# ---------- ContextDefaultsFilter ----------
class TestContextDefaultsFilter:
    def test_adds_missing_defaults(self):
        filt = ContextDefaultsFilter()
        record = logging.LogRecord(
            name="test", level=logging.INFO, pathname="", lineno=0,
            msg="hello", args=(), exc_info=None,
        )
        result = filt.filter(record)
        assert result is True
        assert record.platform == "-"
        assert record.category == "-"

    def test_preserves_existing_values(self):
        filt = ContextDefaultsFilter()
        record = logging.LogRecord(
            name="test", level=logging.INFO, pathname="", lineno=0,
            msg="hello", args=(), exc_info=None,
        )
        record.platform = "amazon"
        filt.filter(record)
        assert record.platform == "amazon"


# ---------- Exception hierarchy ----------
class TestExceptionHierarchy:
    def test_collection_error_is_scraper_error(self):
        assert issubclass(CollectionError, ScraperError)

    def test_parse_error_is_scraper_error(self):
        assert issubclass(ParseError, ScraperError)

    def test_normalization_error_is_scraper_error(self):
        assert issubclass(NormalizationError, ScraperError)

    def test_validation_error_is_scraper_error(self):
        assert issubclass(ValidationError, ScraperError)

    def test_taxonomy_mapping_error_is_scraper_error(self):
        assert issubclass(TaxonomyMappingError, ScraperError)

    def test_block_detected_error_has_telemetry(self):
        exc = BlockDetectedError("blocked", telemetry={"url": "/test", "status_code": 503})
        assert exc.telemetry["url"] == "/test"
        assert exc.telemetry["status_code"] == 503


# ---------- seed_categories command ----------
@pytest.mark.django_db
class TestSeedCategoriesCommand:
    def test_seeds_all_categories(self):
        call_command("seed_categories")
        assert Category.objects.count() == len(ARABIC_CATEGORIES)
        for name in ARABIC_CATEGORIES:
            assert Category.objects.filter(name_ar=name).exists()

    def test_idempotent(self):
        call_command("seed_categories")
        call_command("seed_categories")
        assert Category.objects.count() == len(ARABIC_CATEGORIES)
