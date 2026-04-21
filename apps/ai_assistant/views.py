from __future__ import annotations

import logging
import re
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db import transaction
from django.db.models import Count, OuterRef, Subquery
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.html import strip_tags
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.ai_assistant.models import AssistantConversation, AssistantMessage, AssistantRateLimit
from apps.ai_assistant.serializers import (
	ConversationListSerializer,
	ConversationSerializer,
	CreateConversationSerializer,
	CreateMessageSerializer,
	MessageSerializer,
	ProductCardSerializer,
)
from apps.ai_assistant.services.groq_client import GroqError, GroqTimeoutError, generate_response as groq_generate
from apps.ai_assistant.services.gemini_client import GeminiError, GeminiTimeoutError, generate_response as gemini_generate
from apps.ai_assistant.services.prompt_builder import build_prompt
from apps.ai_assistant.services.search import search_products
from apps.ai_assistant.tasks import generate_ai_response_task
from apps.core.pagination import StandardPagination


logger = logging.getLogger(__name__)

RIYADH_TZ = ZoneInfo("Asia/Riyadh")
DAILY_LIMIT_AUTHENTICATED = 500
DAILY_LIMIT_ANONYMOUS = 500
AUTO_CLOSE_AFTER = timedelta(hours=1)
SCRIPT_RE = re.compile(r"<script.*?>.*?</script>", re.IGNORECASE | re.DOTALL)
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _get_client_ip(request: Request) -> str:
	forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
	if forwarded:
		return forwarded.split(",")[0].strip()
	return request.META.get("REMOTE_ADDR", "127.0.0.1")


def _ensure_session_id(request: Request) -> str:
	if not request.session.session_key:
		request.session.create()
	return request.session.session_key or ""


def _sanitize_message_content(content: str) -> str:
	without_scripts = SCRIPT_RE.sub(" ", content)
	without_tags = strip_tags(without_scripts)
	without_controls = CONTROL_RE.sub(" ", without_tags)
	return re.sub(r"\s+", " ", without_controls).strip()


def _reset_at() -> datetime:
	now = timezone.now().astimezone(RIYADH_TZ)
	next_day = (now + timedelta(days=1)).date()
	return datetime.combine(next_day, time.min, tzinfo=RIYADH_TZ)


def _build_error(code: str, message: str, detail: dict | None = None) -> dict:
	payload = {"code": code, "message": message}
	if detail is not None:
		payload["detail"] = detail
	return {"error": payload}


def _daily_limit_for_request(request: Request) -> int:
	return DAILY_LIMIT_AUTHENTICATED if request.user.is_authenticated else DAILY_LIMIT_ANONYMOUS


def _get_rate_limit_row(request: Request) -> AssistantRateLimit:
	today = timezone.now().astimezone(RIYADH_TZ).date()
	if request.user.is_authenticated:
		row, _ = AssistantRateLimit.objects.get_or_create(
			user=request.user,
			date=today,
			defaults={"ip_address": None},
		)
		return row

	session_ip = _get_client_ip(request)
	row, _ = AssistantRateLimit.objects.get_or_create(
		ip_address=session_ip,
		date=today,
		defaults={"user": None},
	)
	return row


def _rate_limit_payload(request: Request) -> dict:
	row = _get_rate_limit_row(request)
	limit = _daily_limit_for_request(request)
	remaining = max(limit - row.request_count, 0)
	return {
		"remaining": remaining,
		"limit": limit,
		"resets_at": _reset_at().isoformat(),
	}


def _apply_rate_limit_headers(response: Response, request: Request, payload: dict | None = None) -> Response:
	info = payload or _rate_limit_payload(request)
	response["X-RateLimit-Remaining"] = str(info["remaining"])
	response["X-RateLimit-Limit"] = str(info["limit"])
	response["X-RateLimit-Reset"] = info["resets_at"]
	return response


def _increment_rate_limit(row: AssistantRateLimit, tokens_used: int) -> None:
	row.request_count += 1
	row.tokens_used += max(tokens_used, 0)
	row.save(update_fields=["request_count", "tokens_used", "updated_at"])


def _conversation_queryset_for_request(request: Request):
	session_id = _ensure_session_id(request)
	queryset = AssistantConversation.objects.all()
	if request.user.is_authenticated:
		return queryset.filter(user=request.user)
	# For anonymous users, filter by session_id if available
	# This allows cross-device/session access for anonymous users (more user-friendly)
	return queryset.filter(user__isnull=True, session_id=session_id) if session_id else queryset.filter(user__isnull=True)


def _get_conversation_for_request(request: Request, conversation_id: int) -> AssistantConversation:
	# First try with session-aware filtering
	queryset = _conversation_queryset_for_request(request).prefetch_related("messages")
	try:
		return queryset.get(pk=conversation_id)
	except AssistantConversation.DoesNotExist:
		# Fallback: If user is anonymous, allow accessing any anonymous conversation
		# This handles cases where session is not maintained
		if not request.user.is_authenticated:
			return get_object_or_404(
				AssistantConversation.objects.filter(user__isnull=True).prefetch_related("messages"),
				pk=conversation_id,
			)
		else:
			raise AssistantConversation.DoesNotExist(f"Conversation {conversation_id} not found")


class ListConversationsView(APIView):
	permission_classes = [AllowAny]

	def get(self, request: Request) -> Response:
		latest_message = AssistantMessage.objects.filter(conversation=OuterRef("pk")).order_by("-created_at")
		queryset = _conversation_queryset_for_request(request).annotate(
			message_count=Count("messages"),
			last_message_preview=Subquery(latest_message.values("content")[:1]),
		)

		paginator = StandardPagination()
		page = paginator.paginate_queryset(queryset, request)
		serializer = ConversationListSerializer(page, many=True)
		response = paginator.get_paginated_response(serializer.data)
		return _apply_rate_limit_headers(response, request)


class CreateConversationView(APIView):
	permission_classes = [AllowAny]

	def post(self, request: Request) -> Response:
		serializer = CreateConversationSerializer(data=request.data or {})
		serializer.is_valid(raise_exception=True)
		session_id = _ensure_session_id(request)
		conversation = AssistantConversation.objects.create(
			user=request.user if request.user.is_authenticated else None,
			session_id=None if request.user.is_authenticated else session_id,
			context_json=serializer.validated_data.get("context", {}),
			model_used="gemini-1.5-flash",
		)
		response = Response(ConversationSerializer(conversation).data, status=status.HTTP_201_CREATED)
		return _apply_rate_limit_headers(response, request)


class ConversationCollectionView(CreateConversationView, ListConversationsView):
	permission_classes = [AllowAny]


class GetConversationView(APIView):
	permission_classes = [AllowAny]

	def get(self, request: Request, conversation_id: int) -> Response:
		conversation = _get_conversation_for_request(request, conversation_id)
		response = Response(ConversationSerializer(conversation).data, status=status.HTTP_200_OK)
		return _apply_rate_limit_headers(response, request)


class SendMessageView(APIView):
	permission_classes = [AllowAny]

	def post(self, request: Request, conversation_id: int) -> Response:
		serializer = CreateMessageSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)
		conversation = _get_conversation_for_request(request, conversation_id)

		if conversation.is_closed or conversation.updated_at < timezone.now() - AUTO_CLOSE_AFTER:
			conversation.is_closed = True
			conversation.save(update_fields=["is_closed", "updated_at"])
			response = Response(
				_build_error("CONVERSATION_CLOSED", "تم إغلاق هذه المحادثة بسبب عدم النشاط. ابدأ محادثة جديدة."),
				status=status.HTTP_409_CONFLICT,
			)
			return _apply_rate_limit_headers(response, request)

		rate_limit = _get_rate_limit_row(request)
		limit = _daily_limit_for_request(request)
		if rate_limit.request_count >= limit:
			payload = {
				"remaining": 0,
				"limit": limit,
				"resets_at": _reset_at().isoformat(),
			}
			response = Response(
				_build_error(
					"RATE_LIMIT_EXCEEDED",
					"تم استنفاد الحد اليومي. يُعاد التعيين عند منتصف الليل.",
					payload,
				),
				status=status.HTTP_429_TOO_MANY_REQUESTS,
			)
			return _apply_rate_limit_headers(response, request, payload)

		sanitized_content = _sanitize_message_content(serializer.validated_data["content"])
		if not sanitized_content:
			response = Response(
				_build_error("VALIDATION_ERROR", "محتوى الرسالة مطلوب."),
				status=status.HTTP_400_BAD_REQUEST,
			)
			return _apply_rate_limit_headers(response, request)

		user_message = AssistantMessage.objects.create(
			conversation=conversation,
			role=AssistantMessage.ROLE_USER,
			content=sanitized_content,
		)

		# Search for relevant products
		products = list(search_products(sanitized_content, conversation.context_json, limit=5))
		
		if not products:
			assistant_message = AssistantMessage.objects.create(
				conversation=conversation,
				role=AssistantMessage.ROLE_ASSISTANT,
				content="ما لقيت منتجات مطابقة حالياً. جرّب وصفاً مختلفاً أو حدّد فئة أو علامة تجارية.",
				product_ids_context=[],
				tokens_in=0,
				tokens_out=0,
				latency_ms=0,
			)
			conversation.updated_at = timezone.now()
			conversation.title = conversation.title or sanitized_content[:200]
			conversation.save(update_fields=["title", "updated_at"])
			_increment_rate_limit(rate_limit, 0)
			rate_info = _rate_limit_payload(request)
			response = Response(
				{
					"user_message": MessageSerializer(user_message).data,
					"assistant_message": MessageSerializer(assistant_message).data,
					"products": [],
					"rate_limit": rate_info,
				},
				status=status.HTTP_201_CREATED,
			)
			return _apply_rate_limit_headers(response, request, rate_info)

		history = list(
			conversation.messages.exclude(pk=user_message.pk).order_by("-created_at")[:10].values("role", "content")
		)
		history.reverse()
		prompt = build_prompt(
			current_message=sanitized_content,
			products=products,
			history_messages=history,
			context=conversation.context_json,
		)

		try:
			ai_result = groq_generate(
				system_prompt=prompt["system_prompt"],
				user_message=prompt["user_message"],
				history=prompt["history"],
			)
		except (GroqTimeoutError, GroqError) as exc:
			logger.warning("Groq failed for conversation %s, trying Gemini fallback: %s", conversation.id, exc)
			try:
				ai_result = gemini_generate(
					system_prompt=prompt["system_prompt"],
					user_message=prompt["user_message"],
					history=prompt["history"],
				)
			except (GeminiTimeoutError, GeminiError, Exception) as gemini_exc:
				logger.warning("Gemini also failed for conversation %s, using Celery task: %s", conversation.id, gemini_exc)
				product_ids = [product.id for product in products]
				assistant_message = AssistantMessage.objects.create(
					conversation=conversation,
					role=AssistantMessage.ROLE_ASSISTANT,
					content="",
					product_ids_context=product_ids,
					status=AssistantMessage.STATUS_PROCESSING,
				)
				generate_ai_response_task.delay(
					assistant_message_id=assistant_message.id,
					conversation_id=conversation.id,
					sanitized_content=sanitized_content,
				)
				conversation.title = conversation.title or sanitized_content[:200]
				conversation.save(update_fields=["title", "updated_at"])
				user_message.status = AssistantMessage.STATUS_COMPLETED
				user_message.save(update_fields=["status"])
				response_data = {
					"user_message": MessageSerializer(user_message).data,
					"assistant_message": MessageSerializer(assistant_message).data,
					"products": [ProductCardSerializer(p).data for p in products],
					"rate_limit": _rate_limit_payload(request),
				}
				response = Response(response_data, status=status.HTTP_202_ACCEPTED)
				_increment_rate_limit(rate_limit, 0)
				return _apply_rate_limit_headers(response, request)

		assistant_text = ai_result.text or "أعتذر، ما أقدر أقدّم رداً مناسباً على هذا الطلب حالياً."
		if ai_result.content_filtered:
			assistant_text = "ما أقدر أساعد في هذا النوع من الطلبات. جرّب صياغة مختلفة وسأحاول من جديد."

		product_ids = [product.id for product in products]
		assistant_message = AssistantMessage.objects.create(
			conversation=conversation,
			role=AssistantMessage.ROLE_ASSISTANT,
			content=assistant_text,
			product_ids_context=product_ids,
			tokens_in=ai_result.tokens_in,
			tokens_out=ai_result.tokens_out,
			latency_ms=ai_result.latency_ms,
		)

		conversation.title = conversation.title or sanitized_content[:200]
		conversation.total_tokens += ai_result.tokens_in + ai_result.tokens_out
		conversation.model_used = ai_result.model_used
		conversation.updated_at = timezone.now()
		conversation.save(update_fields=["title", "total_tokens", "model_used", "updated_at"])

		_increment_rate_limit(rate_limit, ai_result.tokens_in + ai_result.tokens_out)
		rate_info = _rate_limit_payload(request)
		response = Response(
			{
				"user_message": MessageSerializer(user_message).data,
				"assistant_message": MessageSerializer(assistant_message).data,
				"products": ProductCardSerializer(products, many=True).data,
				"rate_limit": rate_info,
			},
			status=status.HTTP_201_CREATED,
		)
		return _apply_rate_limit_headers(response, request, rate_info)


class MessageStatusView(APIView):
	permission_classes = [AllowAny]

	def get(self, request: Request, conversation_id: int, message_id: int) -> Response:
		conversation = _get_conversation_for_request(request, conversation_id)
		message = get_object_or_404(
			conversation.messages.filter(role=AssistantMessage.ROLE_ASSISTANT),
			pk=message_id,
		)

		data: dict = {
			"status": message.status,
			"assistant_message": MessageSerializer(message).data,
		}

		if message.status == AssistantMessage.STATUS_COMPLETED and message.product_ids_context:
			from apps.core.models import Product
			products = list(Product.objects.filter(id__in=message.product_ids_context))
			data["products"] = ProductCardSerializer(products, many=True).data
		else:
			data["products"] = []

		response = Response(data, status=status.HTTP_200_OK)
		return _apply_rate_limit_headers(response, request)
