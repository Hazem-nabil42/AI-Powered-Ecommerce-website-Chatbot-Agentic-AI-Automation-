from __future__ import annotations

from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models


class AssistantConversation(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assistant_conversations",
    )
    session_id = models.CharField(max_length=64, null=True, blank=True)
    title = models.CharField(max_length=200, null=True, blank=True)
    context_json = models.JSONField(default=dict, blank=True)
    model_used = models.CharField(max_length=50, default="gemini-1.5-flash")
    total_tokens = models.PositiveIntegerField(default=0)
    is_closed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["user"], name="idx_asst_conv_user"),
            models.Index(fields=["created_at"], name="idx_asst_conv_created"),
            models.Index(fields=["updated_at"], name="idx_asst_conv_updated"),
        ]
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return self.title or f"Conversation #{self.pk}"


class AssistantMessage(models.Model):
    ROLE_USER = "user"
    ROLE_ASSISTANT = "assistant"
    ROLE_SYSTEM = "system"
    ROLE_CHOICES = (
        (ROLE_USER, "User"),
        (ROLE_ASSISTANT, "Assistant"),
        (ROLE_SYSTEM, "System"),
    )

    STATUS_COMPLETED = "completed"
    STATUS_PROCESSING = "processing"
    STATUS_FAILED = "failed"
    STATUS_CHOICES = (
        (STATUS_COMPLETED, "Completed"),
        (STATUS_PROCESSING, "Processing"),
        (STATUS_FAILED, "Failed"),
    )

    conversation = models.ForeignKey(
        AssistantConversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    content = models.TextField()
    product_ids_context = ArrayField(
        base_field=models.IntegerField(),
        null=True,
        blank=True,
        default=list,
    )
    tokens_in = models.PositiveIntegerField(null=True, blank=True)
    tokens_out = models.PositiveIntegerField(null=True, blank=True)
    latency_ms = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(
        max_length=12,
        choices=STATUS_CHOICES,
        default=STATUS_COMPLETED,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["conversation"], name="idx_asst_msg_conv"),
            models.Index(fields=["created_at"], name="idx_asst_msg_created"),
        ]
        ordering = ["created_at"]


class AssistantRateLimit(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="assistant_rate_limits",
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    date = models.DateField()
    request_count = models.PositiveIntegerField(default=0)
    tokens_used = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "date"],
                condition=models.Q(user__isnull=False),
                name="uq_asst_rl_user_date",
            ),
            models.UniqueConstraint(
                fields=["ip_address", "date"],
                condition=models.Q(ip_address__isnull=False),
                name="uq_asst_rl_ip_date",
            ),
            models.CheckConstraint(
                check=(models.Q(user__isnull=False, ip_address__isnull=True) | models.Q(user__isnull=True, ip_address__isnull=False)),
                name="ck_asst_rl_actor_xor",
            ),
        ]
        indexes = [
            models.Index(fields=["date"], name="idx_asst_rl_date"),
            models.Index(fields=["updated_at"], name="idx_asst_rl_updated"),
        ]

    def __str__(self) -> str:
        actor = self.user_id or self.ip_address or "unknown"
        return f"{actor} @ {self.date}"