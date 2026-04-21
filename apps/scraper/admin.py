from django.contrib import admin

from apps.core.models import AdminAuditLog
from apps.scraper.models import IngestionRun, ReviewQueue


class ReviewQueueAdmin(admin.ModelAdmin):
    list_display = ("id", "status", "platform", "reason_code", "created_at")
    list_filter = ("status", "platform")
    ordering = ("-created_at",)
    readonly_fields = ("run", "platform", "source_product_id", "reason_code", "reason_detail", "payload_json", "created_at")
    actions = ["approve_selected", "reject_selected"]

    def save_model(self, request, obj, form, change):
        if change and "status" in form.changed_data:
            before_status = form.initial.get("status", "")
            AdminAuditLog.objects.create(
                actor=request.user,
                action="status_change",
                target_type="ReviewQueue",
                target_id=str(obj.id),
                before_state={"status": before_status},
                after_state={"status": obj.status},
            )
        super().save_model(request, obj, form, change)

    @admin.action(description="Approve selected review items")
    def approve_selected(self, request, queryset):
        for item in queryset.filter(status=ReviewQueue.STATUS_PENDING):
            before = item.status
            item.status = ReviewQueue.STATUS_APPROVED
            item.save(update_fields=["status"])
            AdminAuditLog.objects.create(
                actor=request.user,
                action="approve",
                target_type="ReviewQueue",
                target_id=str(item.id),
                before_state={"status": before},
                after_state={"status": item.status},
            )

    @admin.action(description="Reject selected review items")
    def reject_selected(self, request, queryset):
        for item in queryset.filter(status=ReviewQueue.STATUS_PENDING):
            before = item.status
            item.status = ReviewQueue.STATUS_REJECTED
            item.save(update_fields=["status"])
            AdminAuditLog.objects.create(
                actor=request.user,
                action="reject",
                target_type="ReviewQueue",
                target_id=str(item.id),
                before_state={"status": before},
                after_state={"status": item.status},
            )


class ReviewQueueInline(admin.TabularInline):
    model = ReviewQueue
    extra = 0
    readonly_fields = ("platform", "source_product_id", "reason_code", "status", "created_at")
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


class IngestionRunAdmin(admin.ModelAdmin):
    list_display = ("id", "source", "category_slug", "status", "started_at", "finished_at")
    list_filter = ("status", "source")
    ordering = ("-started_at",)
    inlines = [ReviewQueueInline]
    readonly_fields = (
        "source", "category_slug", "status", "started_at", "finished_at", "stats_json",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register(ReviewQueue, ReviewQueueAdmin)
admin.site.register(IngestionRun, IngestionRunAdmin)
