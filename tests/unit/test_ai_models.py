"""
T221 — AI model tests: AssistantConversation, AssistantMessage, AssistantRateLimit.
"""

import pytest
from django.db import IntegrityError
from django.utils import timezone

from apps.ai_assistant.models import (
    AssistantConversation,
    AssistantMessage,
    AssistantRateLimit,
)
from tests.factories import (
    ConversationFactory,
    MessageFactory,
    RateLimitFactory,
    AnonymousRateLimitFactory,
    UserFactory,
)


@pytest.mark.django_db
class TestAssistantConversationModel:
    def test_create_with_user(self):
        user = UserFactory()
        conv = ConversationFactory(user=user)
        assert conv.pk is not None
        assert conv.user == user

    def test_create_anonymous(self):
        conv = AssistantConversation.objects.create(
            user=None,
            session_id="sess-abc123",
            model_used="gemini-2.0-flash",
        )
        assert conv.pk is not None
        assert conv.user is None

    def test_default_model_used(self):
        conv = ConversationFactory()
        assert conv.model_used == "gemini-2.0-flash"

    def test_total_tokens_default_zero(self):
        conv = ConversationFactory()
        assert conv.total_tokens == 0

    def test_total_tokens_increment(self):
        conv = ConversationFactory(total_tokens=0)
        conv.total_tokens += 100
        conv.save()
        conv.refresh_from_db()
        assert conv.total_tokens == 100

    def test_is_closed_default_false(self):
        conv = ConversationFactory()
        assert conv.is_closed is False

    def test_str_method_with_title(self):
        conv = ConversationFactory(title="Test Conversation")
        assert "Test Conversation" in str(conv)

    def test_str_method_without_title(self):
        conv = AssistantConversation.objects.create(
            user=None, title=None, model_used="gemini-2.0-flash"
        )
        assert str(conv) != ""


@pytest.mark.django_db
class TestAssistantMessageModel:
    def test_create_user_message(self):
        conv = ConversationFactory()
        msg = MessageFactory(conversation=conv, role=AssistantMessage.ROLE_USER)
        assert msg.role == "user"

    def test_default_status_completed(self):
        msg = MessageFactory()
        assert msg.status == AssistantMessage.STATUS_COMPLETED

    def test_status_transitions(self):
        msg = MessageFactory(status=AssistantMessage.STATUS_PROCESSING)
        assert msg.status == "processing"
        msg.status = AssistantMessage.STATUS_COMPLETED
        msg.save()
        msg.refresh_from_db()
        assert msg.status == "completed"

    def test_status_failed(self):
        msg = MessageFactory(status=AssistantMessage.STATUS_FAILED)
        assert msg.status == "failed"

    def test_product_ids_context_default_empty(self):
        msg = MessageFactory()
        assert msg.product_ids_context == [] or msg.product_ids_context is None

    def test_message_cascade_on_conversation_delete(self):
        conv = ConversationFactory()
        MessageFactory(conversation=conv)
        conv_id = conv.pk
        conv.delete()
        assert not AssistantMessage.objects.filter(conversation_id=conv_id).exists()


@pytest.mark.django_db
class TestAssistantRateLimitModel:
    def test_create_user_rate_limit(self):
        user = UserFactory()
        rl = RateLimitFactory(user=user)
        assert rl.user == user
        assert rl.ip_address is None

    def test_create_anonymous_rate_limit(self):
        rl = AnonymousRateLimitFactory(ip_address="192.168.1.1")
        assert rl.user is None
        assert rl.ip_address == "192.168.1.1"

    def test_unique_user_date_constraint(self):
        user = UserFactory()
        today = timezone.now().date()
        RateLimitFactory(user=user, date=today)
        with pytest.raises(IntegrityError):
            AssistantRateLimit.objects.create(
                user=user, ip_address=None, date=today, request_count=1
            )

    def test_unique_ip_date_constraint(self):
        today = timezone.now().date()
        AnonymousRateLimitFactory(ip_address="10.0.0.1", date=today)
        with pytest.raises(IntegrityError):
            AssistantRateLimit.objects.create(
                user=None, ip_address="10.0.0.1", date=today, request_count=1
            )

    def test_request_count_increment(self):
        rl = RateLimitFactory(request_count=0)
        rl.request_count += 1
        rl.save()
        rl.refresh_from_db()
        assert rl.request_count == 1

    def test_str_method(self):
        user = UserFactory()
        rl = RateLimitFactory(user=user)
        assert str(rl) != ""
