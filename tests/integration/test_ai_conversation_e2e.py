"""
T241 — AI conversation end-to-end integration test.

Tests:
1. Create conversation → send message → Gemini (mocked success) → HTTP 201 → status=completed
2. Gemini failure → HTTP 202 → OpenRouter fallback task runs synchronously in eager mode
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from rest_framework.test import APIClient

from apps.ai_assistant.models import AssistantConversation, AssistantMessage
from apps.ai_assistant.services.gemini_client import GeminiError, GeminiResult
from tests.factories import ProductFactory, UserFactory


pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _make_gemini_result(
    text="هذا هو الجواب", tokens_in=10, tokens_out=20, content_filtered=False
):
    return GeminiResult(
        text=text,
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        latency_ms=150,
        model_used="gemini-2.0-flash",
        content_filtered=content_filtered,
    )


class TestAIConversationE2E:
    conversation_url = "/api/v1/assistant/conversations/"

    def _create_conversation(self, client):
        resp = client.post(self.conversation_url, {}, format="json")
        assert resp.status_code == 201
        return resp.data["id"]

    def _send_message_url(self, conv_id):
        return f"/api/v1/assistant/conversations/{conv_id}/messages/"

    @patch("apps.ai_assistant.views.generate_response")
    @patch("apps.ai_assistant.views.search_products")
    def test_successful_conversation_flow(self, mock_search, mock_generate):
        """Create conv → send message → Gemini mocked → 201 with completed message."""
        product = ProductFactory(deal_status="active_deal", title_en="Samsung Galaxy")
        mock_search.return_value = [product]
        mock_generate.return_value = _make_gemini_result(
            text="يمكنني توصيتك بـ Samsung Galaxy"
        )

        user = UserFactory()
        client = APIClient()
        client.force_authenticate(user=user)

        conv_id = self._create_conversation(client)
        resp = client.post(
            self._send_message_url(conv_id),
            {"content": "أريد هاتف جيد"},
            format="json",
        )

        assert resp.status_code == 201
        assert (
            resp.data["assistant_message"]["content"]
            == "يمكنني توصيتك بـ Samsung Galaxy"
        )
        assert len(resp.data["products"]) >= 1
        assert "rate_limit" in resp.data

    @patch("apps.ai_assistant.views.generate_response")
    @patch("apps.ai_assistant.views.search_products")
    def test_token_counts_recorded(self, mock_search, mock_generate):
        """Token counts are stored on the assistant message."""
        product = ProductFactory(deal_status="active_deal")
        mock_search.return_value = [product]
        mock_generate.return_value = _make_gemini_result(tokens_in=15, tokens_out=30)

        user = UserFactory()
        client = APIClient()
        client.force_authenticate(user=user)

        conv_id = self._create_conversation(client)
        resp = client.post(
            self._send_message_url(conv_id),
            {"content": "أريد لابتوب"},
            format="json",
        )

        assert resp.status_code == 201
        msg_data = resp.data["assistant_message"]
        assert msg_data["tokens_in"] == 15
        assert msg_data["tokens_out"] == 30

    @patch("apps.ai_assistant.views.generate_ai_response_task")
    @patch("apps.ai_assistant.views.generate_response")
    @patch("apps.ai_assistant.views.search_products")
    def test_gemini_failure_falls_back_to_202(
        self, mock_search, mock_generate, mock_task
    ):
        """Gemini failure → 202 Accepted with PROCESSING status."""
        product = ProductFactory(deal_status="active_deal")
        mock_search.return_value = [product]
        mock_generate.side_effect = GeminiError("Gemini API error")
        mock_task.delay = MagicMock()

        user = UserFactory()
        client = APIClient()
        client.force_authenticate(user=user)

        conv_id = self._create_conversation(client)
        resp = client.post(
            self._send_message_url(conv_id),
            {"content": "أريد جهاز"},
            format="json",
        )

        assert resp.status_code == 202
        assert (
            resp.data["assistant_message"]["status"]
            == AssistantMessage.STATUS_PROCESSING
        )
        mock_task.delay.assert_called_once()

    @patch("apps.ai_assistant.views.generate_response")
    @patch("apps.ai_assistant.views.search_products")
    def test_conversation_title_set_after_first_message(
        self, mock_search, mock_generate
    ):
        """Conversation title set to first message content."""
        product = ProductFactory(deal_status="active_deal")
        mock_search.return_value = [product]
        mock_generate.return_value = _make_gemini_result()

        user = UserFactory()
        client = APIClient()
        client.force_authenticate(user=user)

        conv_id = self._create_conversation(client)
        message_content = "أريد سماعات جيدة"
        client.post(
            self._send_message_url(conv_id),
            {"content": message_content},
            format="json",
        )

        conv = AssistantConversation.objects.get(pk=conv_id)
        assert conv.title == message_content

    @patch("apps.ai_assistant.views.search_products")
    def test_no_products_returns_canned_response_with_201(self, mock_search):
        """No matching products → canned Arabic response → 201."""
        mock_search.return_value = []

        user = UserFactory()
        client = APIClient()
        client.force_authenticate(user=user)

        conv_id = self._create_conversation(client)
        resp = client.post(
            self._send_message_url(conv_id),
            {"content": "شيء غير موجود xyz123"},
            format="json",
        )

        assert resp.status_code == 201
        assert resp.data["products"] == []
        assert "ما لقيت" in resp.data["assistant_message"]["content"]

    def test_message_status_view_returns_completed(self):
        """Poll message status view after message is completed."""
        from tests.factories import ConversationFactory, MessageFactory

        user = UserFactory()
        conv = ConversationFactory(user=user)
        msg = MessageFactory(
            conversation=conv,
            role=AssistantMessage.ROLE_ASSISTANT,
            status=AssistantMessage.STATUS_COMPLETED,
            content="الجواب جاهز",
            product_ids_context=[],
        )

        client = APIClient()
        client.force_authenticate(user=user)
        url = f"/api/v1/assistant/conversations/{conv.id}/messages/{msg.id}/status/"
        resp = client.get(url)

        assert resp.status_code == 200
        assert resp.data["status"] == AssistantMessage.STATUS_COMPLETED
