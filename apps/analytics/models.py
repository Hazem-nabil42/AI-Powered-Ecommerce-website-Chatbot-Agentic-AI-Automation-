from __future__ import annotations

from django.db import models


class AffiliatePlatformSettings(models.Model):
    platform = models.CharField(max_length=16, unique=True)
    affiliate_tag = models.CharField(max_length=255)
    commission_json = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)


class AffiliateClickEvent(models.Model):
    platform = models.CharField(max_length=16)
    source_product_id = models.CharField(max_length=64)
    affiliate_tag = models.CharField(max_length=255)
    referrer = models.CharField(max_length=1000, null=True, blank=True)
    clicked_at = models.DateTimeField(auto_now_add=True)


class NotificationRunMetrics(models.Model):
    """Run-level metrics for notification evaluation cycles."""

    run_type = models.CharField(max_length=32)  # 'alert_check', 'telegram_publish'
    started_at = models.DateTimeField()
    completed_at = models.DateTimeField(null=True, blank=True)
    alerts_evaluated = models.IntegerField(default=0)
    alerts_triggered = models.IntegerField(default=0)
    emails_sent = models.IntegerField(default=0)
    emails_failed = models.IntegerField(default=0)
    telegram_posts_sent = models.IntegerField(default=0)
    telegram_posts_failed = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["run_type", "-started_at"]),
        ]


class NotificationDispatchLog(models.Model):
    """Per-dispatch outcome for alert notifications and telegram posts."""

    STATUS_ATTEMPTED = "attempted"
    STATUS_SENT = "sent"
    STATUS_FAILED = "failed"
    STATUS_POSTED = "posted"
    STATUS_CHOICES = (
        (STATUS_ATTEMPTED, "Attempted"),
        (STATUS_SENT, "Sent"),
        (STATUS_FAILED, "Failed"),
        (STATUS_POSTED, "Posted"),
    )

    CHANNEL_EMAIL = "email"
    CHANNEL_TELEGRAM = "telegram"
    CHANNEL_CHOICES = (
        (CHANNEL_EMAIL, "Email"),
        (CHANNEL_TELEGRAM, "Telegram"),
    )

    channel = models.CharField(max_length=16, choices=CHANNEL_CHOICES)
    alert_id = models.IntegerField(null=True, blank=True)
    product_id = models.IntegerField(null=True, blank=True)
    user_id = models.IntegerField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES)
    retry_count = models.IntegerField(default=0)
    error_message = models.TextField(null=True, blank=True)
    payload_json = models.JSONField(default=dict)
    dispatched_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["channel", "-dispatched_at"]),
            models.Index(fields=["alert_id", "status"]),
            models.Index(fields=["product_id", "channel"]),
        ]
