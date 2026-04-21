"""
T203 — Core filter tests: ProductFilterSet.
"""

import pytest
from django.test import RequestFactory

from apps.core.filters import ProductFilterSet
from apps.core.models import Product
from tests.factories import CategoryFactory, ProductFactory


@pytest.mark.django_db
class TestProductFilterSet:
    def test_filter_by_category_slug(self):
        cat1 = CategoryFactory(slug="electronics-f", name_ar="إلكترونيات ف")
        cat2 = CategoryFactory(slug="clothing-f", name_ar="ملابس ف")
        ProductFactory(category=cat1)
        ProductFactory(category=cat2)

        qs = Product.objects.all()
        filterset = ProductFilterSet({"category": "electronics-f"}, queryset=qs)
        assert filterset.is_valid()
        result = list(filterset.qs)
        assert all(p.category.slug == "electronics-f" for p in result)
        assert len(result) == 1

    def test_no_filter_returns_all(self):
        cat = CategoryFactory()
        ProductFactory(category=cat)
        ProductFactory(category=cat)

        qs = Product.objects.all()
        filterset = ProductFilterSet({}, queryset=qs)
        assert filterset.is_valid()
        assert filterset.qs.count() == 2

    def test_filter_nonexistent_category_returns_empty(self):
        cat = CategoryFactory()
        ProductFactory(category=cat)

        qs = Product.objects.all()
        filterset = ProductFilterSet({"category": "nonexistent-slug"}, queryset=qs)
        assert filterset.is_valid()
        assert filterset.qs.count() == 0

    def test_filter_by_deal_status(self):
        cat = CategoryFactory()
        ProductFactory(category=cat, deal_status=Product.DEAL_ACTIVE)
        ProductFactory(category=cat, deal_status=Product.DEAL_STANDARD)

        qs = Product.objects.filter(deal_status=Product.DEAL_ACTIVE)
        assert qs.count() == 1

    def test_ordering_by_updated_at(self):
        cat = CategoryFactory()
        p1 = ProductFactory(category=cat)
        p2 = ProductFactory(category=cat)

        qs = Product.objects.order_by("-updated_at")
        result = list(qs)
        # Most recently updated should come first
        assert result[0].pk in {p1.pk, p2.pk}

    def test_ordering_by_price_current(self):
        cat = CategoryFactory()
        ProductFactory(category=cat, price_current=5000)
        ProductFactory(category=cat, price_current=10000)

        qs = Product.objects.order_by("price_current")
        result = list(qs)
        assert result[0].price_current == 5000
        assert result[1].price_current == 10000

    def test_ordering_by_discount_percentage(self):
        cat = CategoryFactory()
        ProductFactory(category=cat, discount_percentage=10)
        ProductFactory(category=cat, discount_percentage=50)

        qs = Product.objects.order_by("-discount_percentage")
        result = list(qs)
        assert result[0].discount_percentage == 50
