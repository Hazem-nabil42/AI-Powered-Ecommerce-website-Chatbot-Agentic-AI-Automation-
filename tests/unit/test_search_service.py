"""
T222 — AI Assistant search service tests.

Tests for apps.ai_assistant.services.search.search_products():
- text match on title_ar / title_en / brand / description_ar
- excludes DEAL_EXPIRED products
- context filtering by category_id and platform
- respects the limit parameter
- ordering: highest discount first, then lowest price
"""

from __future__ import annotations

import pytest

from apps.ai_assistant.services.search import search_products
from apps.core.models import Product
from tests.factories import CategoryFactory, ProductFactory


pytestmark = pytest.mark.django_db


class TestSearchProductsBasicMatch:
    def test_matches_title_ar(self):
        product = ProductFactory(
            title_ar="لابتوب سامسونج", deal_status=Product.DEAL_ACTIVE
        )
        results = list(search_products("سامسونج"))
        assert product in results

    def test_matches_title_en(self):
        product = ProductFactory(
            title_en="Samsung Galaxy Laptop", deal_status=Product.DEAL_ACTIVE
        )
        results = list(search_products("Galaxy"))
        assert product in results

    def test_matches_brand(self):
        product = ProductFactory(brand="Apple", deal_status=Product.DEAL_ACTIVE)
        results = list(search_products("Apple"))
        assert product in results

    def test_matches_description_ar(self):
        product = ProductFactory(
            description_ar="وصف طويل للمنتج يحتوي على كلمة جهاز",
            deal_status=Product.DEAL_ACTIVE,
        )
        results = list(search_products("جهاز"))
        assert product in results

    def test_no_match_returns_empty(self):
        ProductFactory(title_en="Laptop", deal_status=Product.DEAL_ACTIVE)
        results = list(search_products("xyz-nonexistent-query-12345"))
        assert results == []


class TestSearchProductsExcludesExpired:
    def test_excludes_expired_deals(self):
        expired = ProductFactory(
            title_en="Expired Widget", deal_status=Product.DEAL_EXPIRED
        )
        results = list(search_products("Widget"))
        assert expired not in results

    def test_includes_standard_non_expired(self):
        # DEAL_STANDARD is not DEAL_EXPIRED — should appear in results
        standard = ProductFactory(
            title_en="Standard Widget", deal_status=Product.DEAL_STANDARD
        )
        results = list(search_products("Standard Widget"))
        assert standard in results

    def test_includes_active_deals(self):
        product = ProductFactory(
            title_en="Active Widget", deal_status=Product.DEAL_ACTIVE
        )
        results = list(search_products("Active Widget"))
        assert product in results


class TestSearchProductsCategoryFilter:
    def test_inactive_category_excluded(self):
        inactive_cat = CategoryFactory(is_active=False)
        product = ProductFactory(
            category=inactive_cat,
            title_en="Hidden Product",
            deal_status=Product.DEAL_ACTIVE,
        )
        results = list(search_products("Hidden Product"))
        assert product not in results

    def test_active_category_included(self):
        active_cat = CategoryFactory(is_active=True)
        product = ProductFactory(
            category=active_cat,
            title_en="Visible Product",
            deal_status=Product.DEAL_ACTIVE,
        )
        results = list(search_products("Visible Product"))
        assert product in results


class TestSearchProductsContextFiltering:
    def test_context_category_id_filter(self):
        cat_a = CategoryFactory(is_active=True)
        cat_b = CategoryFactory(is_active=True)
        p_a = ProductFactory(
            category=cat_a, title_en="Widget A", deal_status=Product.DEAL_ACTIVE
        )
        p_b = ProductFactory(
            category=cat_b, title_en="Widget A", deal_status=Product.DEAL_ACTIVE
        )
        results = list(search_products("Widget A", context={"category_id": cat_a.id}))
        assert p_a in results
        assert p_b not in results

    def test_context_platform_filter(self):
        p_amz = ProductFactory(
            platform="amazon",
            title_en="Platform Widget",
            deal_status=Product.DEAL_ACTIVE,
        )
        p_noon = ProductFactory(
            platform="noon", title_en="Platform Widget", deal_status=Product.DEAL_ACTIVE
        )
        results = list(
            search_products("Platform Widget", context={"platform": "amazon"})
        )
        assert p_amz in results
        assert p_noon not in results

    def test_context_none_returns_all(self):
        p1 = ProductFactory(
            platform="amazon", title_en="Test Item", deal_status=Product.DEAL_ACTIVE
        )
        p2 = ProductFactory(
            platform="noon", title_en="Test Item", deal_status=Product.DEAL_ACTIVE
        )
        results = list(search_products("Test Item", context=None))
        assert p1 in results
        assert p2 in results

    def test_context_empty_dict_no_filter(self):
        p1 = ProductFactory(
            title_en="Empty Context Widget", deal_status=Product.DEAL_ACTIVE
        )
        results = list(search_products("Empty Context Widget", context={}))
        assert p1 in results


class TestSearchProductsLimit:
    def test_default_limit_five(self):
        for i in range(8):
            ProductFactory(title_en="LimitTest", deal_status=Product.DEAL_ACTIVE)
        results = list(search_products("LimitTest"))
        assert len(results) <= 5

    def test_custom_limit(self):
        for i in range(10):
            ProductFactory(title_en="CustomLimit", deal_status=Product.DEAL_ACTIVE)
        results = list(search_products("CustomLimit", limit=3))
        assert len(results) <= 3

    def test_limit_one(self):
        ProductFactory(title_en="SingleResult", deal_status=Product.DEAL_ACTIVE)
        ProductFactory(title_en="SingleResult", deal_status=Product.DEAL_ACTIVE)
        results = list(search_products("SingleResult", limit=1))
        assert len(results) == 1


class TestSearchProductsOrdering:
    def test_higher_discount_ranked_first(self):
        low_disc = ProductFactory(
            title_en="Ordering Product",
            discount_percentage=10,
            deal_status=Product.DEAL_ACTIVE,
        )
        high_disc = ProductFactory(
            title_en="Ordering Product",
            discount_percentage=50,
            deal_status=Product.DEAL_ACTIVE,
        )
        results = list(search_products("Ordering Product", limit=10))
        assert results.index(high_disc) < results.index(low_disc)
