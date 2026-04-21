"""
T223 — AI Assistant prompt builder tests.

Tests for apps.ai_assistant.services.prompt_builder:
- build_prompt returns correct keys
- user_message contains product JSON, filters, and user message
- history is threaded through
- product_ids extracted correctly
- empty products list
- context serialised as JSON
- system_prompt is non-empty and Arabic
"""

from __future__ import annotations

import json

import pytest

from apps.ai_assistant.services.prompt_builder import (
    SYSTEM_PROMPT,
    build_prompt,
    _serialize_products,
)
from tests.factories import CategoryFactory, ProductFactory


pytestmark = pytest.mark.django_db


class TestSerializeProducts:
    def test_returns_list_of_dicts(self):
        product = ProductFactory()
        result = _serialize_products([product])
        assert isinstance(result, list)
        assert len(result) == 1
        assert isinstance(result[0], dict)

    def test_includes_required_fields(self):
        product = ProductFactory()
        result = _serialize_products([product])
        item = result[0]
        assert "id" in item
        assert "title_ar" in item
        assert "title_en" in item
        assert "brand" in item
        assert "platform" in item
        assert "price_current" in item
        assert "price_original" in item
        assert "discount_percentage" in item
        assert "category" in item

    def test_category_name_ar_used(self):
        cat = CategoryFactory(name_ar="إلكترونيات")
        product = ProductFactory(category=cat)
        result = _serialize_products([product])
        assert result[0]["category"] == "إلكترونيات"

    def test_empty_products_list(self):
        result = _serialize_products([])
        assert result == []


class TestBuildPrompt:
    def test_returns_required_keys(self):
        product = ProductFactory()
        result = build_prompt("أريد لابتوب", [product])
        assert "system_prompt" in result
        assert "history" in result
        assert "user_message" in result
        assert "product_ids" in result

    def test_system_prompt_is_set(self):
        product = ProductFactory()
        result = build_prompt("test query", [product])
        assert result["system_prompt"] == SYSTEM_PROMPT
        assert len(result["system_prompt"]) > 10

    def test_user_message_contains_current_message(self):
        product = ProductFactory()
        result = build_prompt("أريد هاتف رخيص", [product])
        assert "أريد هاتف رخيص" in result["user_message"]

    def test_user_message_contains_product_json(self):
        product = ProductFactory(title_ar="هاتف ذكي", brand="Samsung")
        result = build_prompt("query", [product])
        assert (
            "Samsung" in result["user_message"] or "هاتف ذكي" in result["user_message"]
        )

    def test_product_ids_extracted(self):
        p1 = ProductFactory()
        p2 = ProductFactory()
        result = build_prompt("query", [p1, p2])
        assert p1.id in result["product_ids"]
        assert p2.id in result["product_ids"]

    def test_empty_products(self):
        result = build_prompt("query", [])
        assert result["product_ids"] == []
        # user_message should still mention products section
        assert "المنتجات المتاحة" in result["user_message"]

    def test_history_none_defaults_to_empty_list(self):
        product = ProductFactory()
        result = build_prompt("query", [product], history_messages=None)
        assert result["history"] == []

    def test_history_passed_through(self):
        product = ProductFactory()
        history = [
            {"role": "user", "content": "مرحبا"},
            {"role": "assistant", "content": "أهلاً"},
        ]
        result = build_prompt("query", [product], history_messages=history)
        assert result["history"] == history

    def test_context_serialised_in_user_message(self):
        product = ProductFactory()
        ctx = {"category_id": 5, "platform": "amazon"}
        result = build_prompt("query", [product], context=ctx)
        assert "amazon" in result["user_message"]
        assert "5" in result["user_message"]

    def test_context_none_defaults_to_empty(self):
        product = ProductFactory()
        result = build_prompt("query", [product], context=None)
        # Should not crash and filters_text should be empty JSON
        assert "{}" in result["user_message"]

    def test_system_prompt_is_arabic(self):
        # Just verify it contains Arabic characters
        assert any("\u0600" <= ch <= "\u06ff" for ch in SYSTEM_PROMPT)
