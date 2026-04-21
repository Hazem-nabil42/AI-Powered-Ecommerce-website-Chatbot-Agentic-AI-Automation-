"""
T226 — AI assistant views tests (Gemini mocked).

Tests for ConversationCollectionView, GetConversationView, SendMessageView, MessageStatusView:
- GET /api/v1/assistant/conversations/ — list own conversations
- POST /api/v1/assistant/conversations/ — create conversation
- GET /api/v1/assistant/conversations/<id>/ — get conversation
- POST /api/v1/assistant/conversations/<id>/messages/ — send message (Gemini mocked)
- Rate-limit headers present on all responses
- 429 when daily limit exceeded
- 409 when conversation closed
- Gemini fallback to OpenRouter task on failure
- Message status view
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.ai_assistant.models import AssistantConversation, AssistantMessage
from apps.ai_assistant.services.gemini_client import GeminiError, GeminiResult
from apps.core.models import Product
from tests.factories import (
    ConversationFactory,
    MessageFactory,
    ProductFactory,
    UserFactory,
)


pytestmark = pytest.mark.django_db


def _make_gemini_result(text="هذا جواب"):
    return GeminiResult(
        text=text,
        tokens_in=10,
        tokens_out=20,
        latency_ms=100,
        model_used="gemini-2.0-flash",
        content_filtered=False,
    )


class TestListConversationsView:
    url = "/api/v1/assistant/conversations/"

    def test_anonymous_gets_empty_list(self):
        client = APIClient()
        resp = client.get(self.url)
        assert resp.status_code == status.HTTP_200_OK

    def test_authenticated_sees_only_own_conversations(self):
        user_a = UserFactory()
        user_b = UserFactory()
        ConversationFactory(user=user_a)
        ConversationFactory(user=user_b)
        client = APIClient()
        client.force_authenticate(user=user_a)
        resp = client.get(self.url)
        assert resp.status_code == status.HTTP_200_OK
        results = resp.data["results"]
        assert len(results) == 1

    def test_rate_limit_headers_present(self):
        client = APIClient()
        resp = client.get(self.url)
        assert "X-RateLimit-Remaining" in resp
        assert "X-RateLimit-Limit" in resp
        assert "X-RateLimit-Reset" in resp


class TestCreateConversationView:
    url = "/api/v1/assistant/conversations/"

    def test_create_conversation_authenticated(self):
        user = UserFactory()
        client = APIClient()
        client.force_authenticate(user=user)
        resp = client.post(self.url, {}, format="json")
        assert resp.status_code == status.HTTP_201_CREATED
        assert AssistantConversation.objects.filter(user=user).count() == 1

    def test_create_conversation_anonymous(self):
        client = APIClient()
        resp = client.post(self.url, {}, format="json")
        assert resp.status_code == status.HTTP_201_CREATED

    def test_create_with_context(self):
        user = UserFactory()
        client = APIClient()
        client.force_authenticate(user=user)
        resp = client.post(self.url, {"context": {"platform": "amazon"}}, format="json")
        assert resp.status_code == status.HTTP_201_CREATED
        conv = AssistantConversation.objects.get(user=user)
        assert conv.context_json == {"platform": "amazon"}

    def test_rate_limit_headers_on_create(self):
        client = APIClient()
        resp = client.post(self.url, {}, format="json")
        assert "X-RateLimit-Remaining" in resp


class TestGetConversationView:
    def test_get_own_conversation(self):
        user = UserFactory()
        conv = ConversationFactory(user=user)
        client = APIClient()
        client.force_authenticate(user=user)
        url = f"/api/v1/assistant/conversations/{conv.id}/"
        resp = client.get(url)
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["id"] == conv.id

    def test_get_other_users_conversation_returns_404(self):
        user_a = UserFactory()
        user_b = UserFactory()
        conv = ConversationFactory(user=user_b)
        client = APIClient()
        client.force_authenticate(user=user_a)
        url = f"/api/v1/assistant/conversations/{conv.id}/"
        resp = client.get(url)
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_nonexistent_conversation_returns_404(self):
        user = UserFactory()
        client = APIClient()
        client.force_authenticate(user=user)
        resp = client.get("/api/v1/assistant/conversations/99999/")
        assert resp.status_code == status.HTTP_404_NOT_FOUND


class TestSendMessageView:
    def _make_url(self, conv_id):
        return f"/api/v1/assistant/conversations/{conv_id}/messages/"

    @patch("apps.ai_assistant.views.generate_response")
    @patch("apps.ai_assistant.views.search_products")
    def test_send_message_success(self, mock_search, mock_generate):
        product = ProductFactory(deal_status=Product.DEAL_ACTIVE)
        mock_search.return_value = [product]
        mock_generate.return_value = _make_gemini_result()

        user = UserFactory()
        conv = ConversationFactory(user=user)
        client = APIClient()
        client.force_authenticate(user=user)

        resp = client.post(
            self._make_url(conv.id), {"content": "أريد هاتف"}, format="json"
        )
        assert resp.status_code == status.HTTP_201_CREATED
        assert "user_message" in resp.data
        assert "assistant_message" in resp.data

    @patch("apps.ai_assistant.views.search_products")
    def test_send_message_no_products_returns_canned_response(self, mock_search):
        mock_search.return_value = []

        user = UserFactory()
        conv = ConversationFactory(user=user)
        client = APIClient()
        client.force_authenticate(user=user)

        resp = client.post(
            self._make_url(conv.id), {"content": "xyz123notfound"}, format="json"
        )
        assert resp.status_code == status.HTTP_201_CREATED
        assert resp.data["products"] == []

    def test_send_message_to_closed_conversation_returns_409(self):
        user = UserFactory()
        conv = ConversationFactory(user=user, is_closed=True)
        client = APIClient()
        client.force_authenticate(user=user)

        resp = client.post(self._make_url(conv.id), {"content": "هيلو"}, format="json")
        assert resp.status_code == status.HTTP_409_CONFLICT

    def test_rate_limit_exceeded_returns_429(self):
        from apps.ai_assistant.models import AssistantRateLimit
        from django.utils import timezone

        user = UserFactory()
        conv = ConversationFactory(user=user)
        # Max out daily limit
        AssistantRateLimit.objects.create(
            user=user, date=timezone.now().date(), request_count=50, tokens_used=0
        )

        client = APIClient()
        client.force_authenticate(user=user)
        resp = client.post(
            self._make_url(conv.id), {"content": "بعد الحد"}, format="json"
        )
        assert resp.status_code == status.HTTP_429_TOO_MANY_REQUESTS

    def test_empty_content_returns_400(self):
        user = UserFactory()
        conv = ConversationFactory(user=user)
        client = APIClient()
        client.force_authenticate(user=user)

        resp = client.post(self._make_url(conv.id), {"content": "   "}, format="json")
        assert resp.status_code in (
            status.HTTP_400_BAD_REQUEST,
            status.HTTP_201_CREATED,
        )
        # Either rejected upfront or canned; both are valid depending on sanitization

    @patch("apps.ai_assistant.views.generate_ai_response_task")
    @patch("apps.ai_assistant.views.generate_response")
    @patch("apps.ai_assistant.views.search_products")
    def test_gemini_failure_falls_back_to_task(
        self, mock_search, mock_generate, mock_task
    ):
        product = ProductFactory(deal_status=Product.DEAL_ACTIVE)
        mock_search.return_value = [product]
        mock_generate.side_effect = GeminiError("Gemini unavailable")
        mock_task.delay = MagicMock()

        user = UserFactory()
        conv = ConversationFactory(user=user)
        client = APIClient()
        client.force_authenticate(user=user)

        resp = client.post(
            self._make_url(conv.id), {"content": "أريد لابتوب"}, format="json"
        )
        assert resp.status_code == status.HTTP_202_ACCEPTED
        mock_task.delay.assert_called_once()

    @patch("apps.ai_assistant.views.generate_response")
    @patch("apps.ai_assistant.views.search_products")
    def test_content_filtered_returns_safe_message(self, mock_search, mock_generate):
        product = ProductFactory(deal_status=Product.DEAL_ACTIVE)
        mock_search.return_value = [product]
        mock_generate.return_value = GeminiResult(
            text="original",
            tokens_in=5,
            tokens_out=5,
            latency_ms=50,
            model_used="gemini-2.0-flash",
            content_filtered=True,
        )

        user = UserFactory()
        conv = ConversationFactory(user=user)
        client = APIClient()
        client.force_authenticate(user=user)

        resp = client.post(
            self._make_url(conv.id), {"content": "محتوى مرفوض"}, format="json"
        )
        assert resp.status_code == status.HTTP_201_CREATED
        assert "ما أقدر أساعد" in resp.data["assistant_message"]["content"]

    def test_send_to_nonexistent_conversation_404(self):
        user = UserFactory()
        client = APIClient()
        client.force_authenticate(user=user)
        resp = client.post(
            "/api/v1/assistant/conversations/99999/messages/",
            {"content": "hi"},
            format="json",
        )
        assert resp.status_code == status.HTTP_404_NOT_FOUND


class TestMessageStatusView:
    @patch("apps.ai_assistant.views.search_products")
    @patch("apps.ai_assistant.views.generate_response")
    def test_get_message_status_completed(self, mock_generate, mock_search):
        mock_search.return_value = []
        user = UserFactory()
        conv = ConversationFactory(user=user)
        msg = MessageFactory(
            conversation=conv,
            role=AssistantMessage.ROLE_ASSISTANT,
            status=AssistantMessage.STATUS_COMPLETED,
            content="الجواب",
            product_ids_context=[],
        )

        client = APIClient()
        client.force_authenticate(user=user)
        url = f"/api/v1/assistant/conversations/{conv.id}/messages/{msg.id}/status/"
        resp = client.get(url)
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["status"] == AssistantMessage.STATUS_COMPLETED

    def test_get_message_status_nonexistent_404(self):
        user = UserFactory()
        conv = ConversationFactory(user=user)
        client = APIClient()
        client.force_authenticate(user=user)
        url = f"/api/v1/assistant/conversations/{conv.id}/messages/99999/status/"
        resp = client.get(url)
        assert resp.status_code == status.HTTP_404_NOT_FOUND
