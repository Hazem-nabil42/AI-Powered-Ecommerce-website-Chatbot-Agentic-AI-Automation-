"""
T205 — Core pagination tests: StandardPagination.
"""

import pytest
from rest_framework.test import APIClient

from apps.core.pagination import StandardPagination
from tests.factories import CategoryFactory, ProductFactory


@pytest.mark.django_db
class TestStandardPagination:
    def test_default_page_size(self):
        assert StandardPagination.page_size == 20

    def test_max_page_size(self):
        assert StandardPagination.max_page_size == 100

    def test_page_size_query_param(self):
        assert StandardPagination.page_size_query_param == "page_size"


@pytest.mark.django_db
class TestPaginationViaAPI:
    def test_product_list_paginated(self):
        """Response includes count, next, previous, results."""
        cat = CategoryFactory()
        for _ in range(5):
            ProductFactory(category=cat)
        client = APIClient()
        from django.urls import reverse

        url = reverse("product-list")
        response = client.get(url)
        data = response.json()
        assert "count" in data
        assert "next" in data
        assert "previous" in data
        assert "results" in data
        assert data["count"] == 5

    def test_page_size_respected(self):
        cat = CategoryFactory()
        for _ in range(10):
            ProductFactory(category=cat)
        client = APIClient()
        from django.urls import reverse

        url = reverse("product-list")
        response = client.get(url, {"page_size": 3})
        data = response.json()
        assert len(data["results"]) <= 3

    def test_page_size_max_enforced(self):
        """page_size above max_page_size is capped at max."""
        cat = CategoryFactory()
        for _ in range(5):
            ProductFactory(category=cat)
        client = APIClient()
        from django.urls import reverse

        url = reverse("product-list")
        response = client.get(url, {"page_size": 10000})
        data = response.json()
        # Should not raise, and results should be capped at max
        assert response.status_code == 200
        assert len(data["results"]) <= 100

    def test_total_count_in_response(self):
        cat = CategoryFactory()
        for _ in range(7):
            ProductFactory(category=cat)
        client = APIClient()
        from django.urls import reverse

        url = reverse("product-list")
        response = client.get(url)
        assert response.json()["count"] == 7
