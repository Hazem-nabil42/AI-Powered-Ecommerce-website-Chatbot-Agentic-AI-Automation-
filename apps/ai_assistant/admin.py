from __future__ import annotations

from django.contrib import admin
from django.db.models import Avg, Sum
from django.http import HttpRequest
from django.template.response import TemplateResponse
from django.urls import path
from django.utils import timezone

from apps.ai_assistant.models import AssistantConversation, AssistantMessage, AssistantRateLimit


@admin.register(AssistantConversation)
class AssistantConversationAdmin(admin.ModelAdmin):
	list_display = ("id", "title", "user", "session_id", "model_used", "total_tokens", "is_closed", "updated_at")
	list_filter = ("is_closed", "model_used", "created_at", "updated_at")
	readonly_fields = ("created_at", "updated_at", "total_tokens")
	search_fields = ("title", "session_id", "user__email")


@admin.register(AssistantMessage)
class AssistantMessageAdmin(admin.ModelAdmin):
	list_display = ("id", "conversation", "role", "tokens_in", "tokens_out", "latency_ms", "created_at")
	list_filter = ("role", "created_at")
	readonly_fields = ("created_at",)
	search_fields = ("content", "conversation__title")


@admin.register(AssistantRateLimit)
class AssistantRateLimitAdmin(admin.ModelAdmin):
	list_display = ("id", "user", "ip_address", "date", "request_count", "tokens_used", "updated_at")
	list_filter = ("date",)
	readonly_fields = ("created_at", "updated_at")
	search_fields = ("user__email", "ip_address")


def assistant_dashboard_view(request: HttpRequest):
	today = timezone.localdate()
	today_conversations = AssistantConversation.objects.filter(created_at__date=today)
	today_messages = AssistantMessage.objects.filter(created_at__date=today, role=AssistantMessage.ROLE_ASSISTANT)
	context = {
		**admin.site.each_context(request),
		"title": "AI Assistant Dashboard",
		"stats": {
			"conversations": today_conversations.count(),
			"messages": AssistantMessage.objects.filter(created_at__date=today).count(),
			"avg_latency_ms": int(today_messages.aggregate(value=Avg("latency_ms"))["value"] or 0),
			"tokens_used": int(AssistantRateLimit.objects.filter(date=today).aggregate(value=Sum("tokens_used"))["value"] or 0),
			"error_count": 0,
		},
	}
	return TemplateResponse(request, "admin/ai_assistant/dashboard.html", context)


_original_get_urls = admin.site.get_urls


def _assistant_admin_urls():
	return [
		path(
			"ai_assistant/dashboard/",
			admin.site.admin_view(assistant_dashboard_view),
			name="ai-assistant-dashboard",
		)
	]


def _get_urls():
	return _assistant_admin_urls() + _original_get_urls()


admin.site.get_urls = _get_urls
