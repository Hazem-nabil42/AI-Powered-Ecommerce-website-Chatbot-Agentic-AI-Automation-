from __future__ import annotations

import os
from urllib.parse import quote_plus

from rest_framework import serializers

from apps.ai_assistant.models import AssistantConversation, AssistantMessage
from apps.core.models import Product


class ProductCardSerializer(serializers.ModelSerializer):
	source_url = serializers.SerializerMethodField()
	affiliate_url = serializers.SerializerMethodField()

	class Meta:
		model = Product
		fields = [
			"id",
			"title_ar",
			"price_current",
			"price_original",
			"discount_percentage",
			"brand",
			"platform",
			"image_url",
			"source_url",
			"affiliate_url",
		]

	@staticmethod
	def get_source_url(obj: Product) -> str:
		return obj.source_url

	@staticmethod
	def get_affiliate_url(obj: Product) -> str:
		if obj.platform == "noon":
			template = os.environ.get("NOON_AFFILIATE_TEMPLATE", "").strip()
			if template and "{url}" in template:
				return template.replace("{url}", quote_plus(obj.source_url))
			return obj.source_url
		return obj.affiliate_url or obj.source_url


class MessageSerializer(serializers.ModelSerializer):
	class Meta:
		model = AssistantMessage
		fields = [
			"id",
			"role",
			"content",
			"product_ids_context",
			"tokens_in",
			"tokens_out",
			"latency_ms",
			"status",
			"created_at",
		]


class ConversationSerializer(serializers.ModelSerializer):
	context = serializers.JSONField(source="context_json")
	messages = MessageSerializer(many=True, read_only=True)

	class Meta:
		model = AssistantConversation
		fields = [
			"id",
			"title",
			"context",
			"model_used",
			"total_tokens",
			"is_closed",
			"created_at",
			"updated_at",
			"messages",
		]


class ConversationListSerializer(serializers.ModelSerializer):
	message_count = serializers.IntegerField(read_only=True)
	last_message_preview = serializers.CharField(read_only=True, allow_null=True)

	class Meta:
		model = AssistantConversation
		fields = [
			"id",
			"title",
			"is_closed",
			"total_tokens",
			"message_count",
			"last_message_preview",
			"created_at",
			"updated_at",
		]


class CreateConversationSerializer(serializers.Serializer):
	context = serializers.JSONField(required=False, default=dict)


class CreateMessageSerializer(serializers.Serializer):
	content = serializers.CharField(max_length=500, trim_whitespace=True)

	def validate_content(self, value: str) -> str:
		cleaned = value.strip()
		if not cleaned:
			raise serializers.ValidationError("محتوى الرسالة مطلوب.")
		return cleaned
