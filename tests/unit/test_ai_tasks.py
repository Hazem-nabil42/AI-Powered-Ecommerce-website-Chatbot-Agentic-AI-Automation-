"""
T227 — AI assistant Celery tasks tests (OpenRouter mocked).

Tests for:
- cleanup_assistant_conversations: deletes old conversations and rate limits
- generate_ai_response_task: success path, no-products path, OpenRouter failure path
"""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import MagicMock, patch

import pytest
from django.utils import timezone
from freezegun import freeze_time

from apps.ai_assistant.models import (
    AssistantConversation,
    AssistantMessage,
    AssistantRateLimit,
)
from apps.core.models import Product
from apps.ai_assistant.tasks import (
    cleanup_assistant_conversations,
    generate_ai_response_task,
)
from apps.ai_assistant.services.gemini_client import GeminiResult
from tests.factories import (
    AnonymousRateLimitFactory,
    ConversationFactory,
    MessageFactory,
    ProductFactory,
    RateLimitFactory,
    UserFactory,
)


pytestmark = pytest.mark.django_db


class TestCleanupAssistantConversations:
    def test_deletes_old_conversations(self):
        user = UserFactory()
        old_conv = ConversationFactory(user=user)
        # Artificially age the conversation
        cutoff = timezone.now() - timedelta(days=91)
        AssistantConversation.objects.filter(pk=old_conv.pk).update(updated_at=cutoff)

        result = cleanup_assistant_conversations()
        assert result["deleted_conversations"] >= 1
        assert not AssistantConversation.objects.filter(pk=old_conv.pk).exists()

    def test_keeps_recent_conversations(self):
        user = UserFactory()
        recent = ConversationFactory(user=user)

        result = cleanup_assistant_conversations()
        assert AssistantConversation.objects.filter(pk=recent.pk).exists()

    def test_deletes_old_rate_limits(self):
        cutoff = timezone.now() - timedelta(days=91)
        rate_limit = RateLimitFactory()
        AssistantRateLimit.objects.filter(pk=rate_limit.pk).update(updated_at=cutoff)

        result = cleanup_assistant_conversations()
        assert result["deleted_rate_limits"] >= 1
        assert not AssistantRateLimit.objects.filter(pk=rate_limit.pk).exists()

    def test_keeps_recent_rate_limits(self):
        rate_limit = RateLimitFactory()
        result = cleanup_assistant_conversations()
        assert AssistantRateLimit.objects.filter(pk=rate_limit.pk).exists()

    def test_returns_dict_with_counts(self):
        result = cleanup_assistant_conversations()
        assert "deleted_conversations" in result
        assert "deleted_rate_limits" in result


class TestGenerateAiResponseTask:
    def _make_openrouter_result(self, text="إجابة من OpenRouter"):
        return GeminiResult(
            text=text,
            tokens_in=5,
            tokens_out=15,
            latency_ms=200,
            model_used="stepfun/step-3.5-flash",
            content_filtered=False,
        )

    @patch("apps.ai_assistant.tasks.search_products")
    @patch("apps.ai_assistant.tasks.generate_response")
    def test_success_path_updates_message(self, mock_generate, mock_search):
        mock_generate.side_effect = None  # Import the one from tasks module
        product = ProductFactory(deal_status=Product.DEAL_ACTIVE)
        mock_search.return_value = [product]

        # Patch the openrouter generate_response inside the task
        with patch(
            "apps.ai_assistant.services.openrouter_client.generate_response",
            return_value=self._make_openrouter_result(),
        ):
            user = UserFactory()
            conv = ConversationFactory(user=user)
            msg = MessageFactory(
                conversation=conv,
                role=AssistantMessage.ROLE_ASSISTANT,
                status=AssistantMessage.STATUS_PROCESSING,
                content="",
            )

            result = generate_ai_response_task(
                assistant_message_id=msg.id,
                conversation_id=conv.id,
                sanitized_content="أريد لابتوب",
            )

        msg.refresh_from_db()
        assert msg.status == AssistantMessage.STATUS_COMPLETED
        assert msg.content != ""

    @patch("apps.ai_assistant.tasks.search_products")
    def test_no_products_returns_canned_response(self, mock_search):
        mock_search.return_value = []

        user = UserFactory()
        conv = ConversationFactory(user=user)
        msg = MessageFactory(
            conversation=conv,
            role=AssistantMessage.ROLE_ASSISTANT,
            status=AssistantMessage.STATUS_PROCESSING,
            content="",
        )

        result = generate_ai_response_task(
            assistant_message_id=msg.id,
            conversation_id=conv.id,
            sanitized_content="xyz-notfound",
        )

        assert result["status"] == "completed"
        assert result["reason"] == "no_products"
        msg.refresh_from_db()
        assert msg.status == AssistantMessage.STATUS_COMPLETED
        assert "ما لقيت" in msg.content

    def test_data_not_found_returns_failed(self):
        result = generate_ai_response_task(
            assistant_message_id=99999,
            conversation_id=99999,
            sanitized_content="query",
        )
        assert result["status"] == "failed"
        assert result["reason"] == "data_not_found"

    @patch("apps.ai_assistant.tasks.search_products")
    def test_openrouter_failure_marks_message_failed(self, mock_search):
        from apps.ai_assistant.services.openrouter_client import OpenRouterError

        product = ProductFactory(deal_status=Product.DEAL_ACTIVE)
        mock_search.return_value = [product]

        with patch(
            "apps.ai_assistant.tasks.generate_response",
            side_effect=OpenRouterError("service unavailable"),
        ):
            user = UserFactory()
            conv = ConversationFactory(user=user)
            msg = MessageFactory(
                conversation=conv,
                role=AssistantMessage.ROLE_ASSISTANT,
                status=AssistantMessage.STATUS_PROCESSING,
                content="",
            )

            result = generate_ai_response_task(
                assistant_message_id=msg.id,
                conversation_id=conv.id,
                sanitized_content="أريد لابتوب",
            )

        assert result["status"] == "failed"
        msg.refresh_from_db()
        assert msg.status == AssistantMessage.STATUS_FAILED

    @patch("apps.ai_assistant.tasks.search_products")
    def test_content_filtered_uses_safe_message(self, mock_search):
        product = ProductFactory(deal_status=Product.DEAL_ACTIVE)
        mock_search.return_value = [product]

        filtered_result = GeminiResult(
            text="original",
            tokens_in=5,
            tokens_out=5,
            latency_ms=100,
            model_used="stepfun/step-3.5-flash",
            content_filtered=True,
        )

        with patch(
            "apps.ai_assistant.tasks.generate_response", return_value=filtered_result
        ):
            user = UserFactory()
            conv = ConversationFactory(user=user)
            msg = MessageFactory(
                conversation=conv,
                role=AssistantMessage.ROLE_ASSISTANT,
                status=AssistantMessage.STATUS_PROCESSING,
                content="",
            )

            generate_ai_response_task(
                assistant_message_id=msg.id,
                conversation_id=conv.id,
                sanitized_content="محتوى مرفوض",
            )

        msg.refresh_from_db()
        assert "ما أقدر أساعد" in msg.content
