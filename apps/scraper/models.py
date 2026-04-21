from __future__ import annotations

from django.db import models


class IngestionRun(models.Model):
    STATUS_RUNNING = "running"
    STATUS_SUCCESS = "success"
    STATUS_PARTIAL = "partial_success"
    STATUS_FAILED = "failed"
    STATUS_CHOICES = (
        (STATUS_RUNNING, "Running"),
        (STATUS_SUCCESS, "Success"),
        (STATUS_PARTIAL, "Partial Success"),
        (STATUS_FAILED, "Failed"),
    )

    source = models.CharField(max_length=16)
    category_slug = models.CharField(max_length=120)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default=STATUS_RUNNING)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    stats_json = models.JSONField(default=dict)


class IngestionRunItem(models.Model):
    OUTCOME_CREATED = "created"
    OUTCOME_UPDATED = "updated"
    OUTCOME_FAILED = "failed"
    OUTCOME_SKIPPED = "skipped"
    OUTCOME_CHOICES = (
        (OUTCOME_CREATED, "Created"),
        (OUTCOME_UPDATED, "Updated"),
        (OUTCOME_FAILED, "Failed"),
        (OUTCOME_SKIPPED, "Skipped"),
    )

    run = models.ForeignKey(IngestionRun, on_delete=models.CASCADE, related_name="items")
    platform = models.CharField(max_length=16)
    source_product_id = models.CharField(max_length=64, null=True, blank=True)
    outcome = models.CharField(max_length=16, choices=OUTCOME_CHOICES)
    error_details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ReviewQueue(models.Model):
    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = (
        (STATUS_PENDING, "Pending"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_REJECTED, "Rejected"),
    )

    run = models.ForeignKey(IngestionRun, on_delete=models.SET_NULL, null=True, blank=True, related_name="review_items")
    platform = models.CharField(max_length=16)
    source_product_id = models.CharField(max_length=64, null=True, blank=True)
    reason_code = models.CharField(max_length=120)
    reason_detail = models.TextField(blank=True)
    payload_json = models.JSONField(default=dict)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField(auto_now_add=True)


class ScraperLog(models.Model):
    STATUS_SUCCESS = "success"
    STATUS_RETRY = "retry"
    STATUS_FAILED = "failed"
    STATUS_BLOCKED = "blocked"
    STATUS_CHOICES = (
        (STATUS_SUCCESS, "Success"),
        (STATUS_RETRY, "Retry"),
        (STATUS_FAILED, "Failed"),
        (STATUS_BLOCKED, "Blocked"),
    )

    run = models.ForeignKey(IngestionRun, on_delete=models.CASCADE, related_name="scraper_logs")
    platform = models.CharField(max_length=16)
    task_name = models.CharField(max_length=120)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES)
    url = models.URLField(max_length=1000, null=True, blank=True)
    status_code = models.IntegerField(null=True, blank=True)
    latency_ms = models.IntegerField(null=True, blank=True)
    tls_profile = models.CharField(max_length=64, null=True, blank=True)
    error_message = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
