from django.contrib import admin

from apps.core.models import AdminAuditLog


class AdminAuditLogAdmin(admin.ModelAdmin):
    list_display = ("id", "actor", "action", "target_type", "target_id", "created_at")
    list_filter = ("action", "target_type")
    ordering = ("-created_at",)
    readonly_fields = (
        "actor", "action", "target_type", "target_id",
        "before_state", "after_state", "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register(AdminAuditLog, AdminAuditLogAdmin)
