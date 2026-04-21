from __future__ import annotations

import logging
from datetime import timedelta

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from apps.ai_assistant.models import (
    AssistantConversation,
    AssistantMessage,
    AssistantRateLimit,
)

logger = logging.getLogger(__name__)


@shared_task(name="apps.ai_assistant.tasks.cleanup_assistant_conversations")
def cleanup_assistant_conversations() -> dict[str, int]:
    cutoff = timezone.now() - timedelta(days=90)
    deleted_conversations = 0
    deleted_rate_limits = 0

    while True:
        ids = list(
            AssistantConversation.objects.filter(updated_at__lt=cutoff)
            .order_by("pk")
            .values_list("pk", flat=True)[:100]
        )
        if not ids:
            break

        with transaction.atomic():
            deleted_map = AssistantConversation.objects.filter(pk__in=ids).delete()[1]
            deleted_conversations += deleted_map.get(
                "ai_assistant.AssistantConversation", 0
            )

    deleted_rate_limits = (
        AssistantRateLimit.objects.filter(updated_at__lt=cutoff)
        .delete()[1]
        .get(
            "ai_assistant.AssistantRateLimit",
            0,
        )
    )
    return {
        "deleted_conversations": deleted_conversations,
        "deleted_rate_limits": deleted_rate_limits,
    }


@shared_task(
    name="apps.ai_assistant.tasks.generate_ai_response_task",
    bind=True,
    max_retries=1,
    default_retry_delay=5,
)
def generate_ai_response_task(
    self, assistant_message_id: int, conversation_id: int, sanitized_content: str
) -> dict:
    from apps.ai_assistant.services.groq_client import (
        GroqError,
        GroqTimeoutError,
        generate_response,
    )
    from apps.ai_assistant.services.prompt_builder import build_prompt
    from apps.ai_assistant.services.search import search_products

    try:
        conversation = AssistantConversation.objects.get(pk=conversation_id)
        assistant_msg = AssistantMessage.objects.get(pk=assistant_message_id)
    except (AssistantConversation.DoesNotExist, AssistantMessage.DoesNotExist):
        logger.error(
            "Task data not found: message=%s conversation=%s",
            assistant_message_id,
            conversation_id,
        )
        return {"status": "failed", "reason": "data_not_found"}

    products = list(
        search_products(sanitized_content, conversation.context_json, limit=5)
    )
    if not products:
        assistant_msg.content = (
            "ما لقيت منتجات مطابقة حالياً. جرّب وصفاً مختلفاً أو حدّد فئة أو علامة تجارية."
        )
        assistant_msg.product_ids_context = []
        assistant_msg.tokens_in = 0
        assistant_msg.tokens_out = 0
        assistant_msg.latency_ms = 0
        assistant_msg.status = AssistantMessage.STATUS_COMPLETED
        assistant_msg.save(
            update_fields=[
                "content",
                "product_ids_context",
                "tokens_in",
                "tokens_out",
                "latency_ms",
                "status",
            ]
        )
        return {"status": "completed", "reason": "no_products"}

    history = list(
        conversation.messages.exclude(pk=assistant_msg.pk)
        .filter(
            role__in=["user", "assistant"], status=AssistantMessage.STATUS_COMPLETED
        )
        .order_by("-created_at")[:10]
        .values("role", "content")
    )
    history.reverse()

    prompt = build_prompt(
        current_message=sanitized_content,
        products=products,
        history_messages=history,
        context=conversation.context_json,
    )

    try:
        ai_result = generate_response(
            system_prompt=prompt["system_prompt"],
            user_message=prompt["user_message"],
            history=prompt["history"],
        )
    except (GroqTimeoutError, GroqError) as exc:
        logger.exception(
            "Groq failure for conversation %s: %s", conversation_id, exc
        )
        assistant_msg.content = "تعذّر الوصول إلى خدمة المساعد حالياً. حاول لاحقاً."
        assistant_msg.status = AssistantMessage.STATUS_FAILED
        assistant_msg.save(update_fields=["content", "status"])
        return {"status": "failed", "reason": str(exc)}
    except Exception as exc:
        logger.exception(
            "Unexpected Groq failure for conversation %s", conversation_id
        )
        assistant_msg.content = "تعذّر الوصول إلى خدمة المساعد حالياً. حاول لاحقاً."
        assistant_msg.status = AssistantMessage.STATUS_FAILED
        assistant_msg.save(update_fields=["content", "status"])
        return {"status": "failed", "reason": str(exc)}

    assistant_text = (
        ai_result.text or "أعتذر، ما أقدر أقدّم رداً مناسباً على هذا الطلب حالياً."
    )
    if ai_result.content_filtered:
        assistant_text = (
            "ما أقدر أساعد في هذا النوع من الطلبات. جرّب صياغة مختلفة وسأحاول من جديد."
        )

    product_ids = [p.id for p in products]
    assistant_msg.content = assistant_text
    assistant_msg.product_ids_context = product_ids
    assistant_msg.tokens_in = ai_result.tokens_in
    assistant_msg.tokens_out = ai_result.tokens_out
    assistant_msg.latency_ms = ai_result.latency_ms
    assistant_msg.status = AssistantMessage.STATUS_COMPLETED
    assistant_msg.save(
        update_fields=[
            "content",
            "product_ids_context",
            "tokens_in",
            "tokens_out",
            "latency_ms",
            "status",
        ]
    )

    conversation.title = conversation.title or sanitized_content[:200]
    conversation.total_tokens += ai_result.tokens_in + ai_result.tokens_out
    conversation.model_used = ai_result.model_used
    conversation.save(
        update_fields=["title", "total_tokens", "model_used", "updated_at"]
    )

    return {"status": "completed", "message_id": assistant_message_id}
