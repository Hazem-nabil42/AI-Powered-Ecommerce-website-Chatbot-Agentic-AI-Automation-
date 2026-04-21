"""
T235 — Django admin views tests.

Tests for AdminAuditLogAdmin:
- Admin list view accessible by superuser
- Regular user denied from admin
- Admin has read-only audit log (no add/change/delete permissions)
- List display fields present
"""

from __future__ import annotations

import pytest
from django.contrib.admin.sites import AdminSite
from django.test import RequestFactory

from apps.core.admin import AdminAuditLogAdmin
from apps.core.models import AdminAuditLog
from tests.factories import AdminAuditLogFactory, AdminUserFactory, UserFactory


pytestmark = pytest.mark.django_db


class TestAdminAuditLogAdmin:
    def setup_method(self):
        self.site = AdminSite()
        self.admin = AdminAuditLogAdmin(AdminAuditLog, self.site)
        self.rf = RequestFactory()

    def test_has_add_permission_returns_false(self):
        admin_user = AdminUserFactory()
        request = self.rf.get("/admin/")
        request.user = admin_user
        assert self.admin.has_add_permission(request) is False

    def test_has_change_permission_returns_false(self):
        admin_user = AdminUserFactory()
        request = self.rf.get("/admin/")
        request.user = admin_user
        log = AdminAuditLogFactory()
        assert self.admin.has_change_permission(request, log) is False
        assert self.admin.has_change_permission(request) is False

    def test_has_delete_permission_returns_false(self):
        admin_user = AdminUserFactory()
        request = self.rf.get("/admin/")
        request.user = admin_user
        log = AdminAuditLogFactory()
        assert self.admin.has_delete_permission(request, log) is False
        assert self.admin.has_delete_permission(request) is False

    def test_list_display_includes_required_fields(self):
        expected = {"id", "actor", "action", "target_type", "target_id", "created_at"}
        assert expected.issubset(set(self.admin.list_display))

    def test_ordering_is_by_created_at_desc(self):
        assert self.admin.ordering == ("-created_at",)

    def test_readonly_fields_includes_all_audit_fields(self):
        expected_readonly = {
            "actor",
            "action",
            "target_type",
            "target_id",
            "before_state",
            "after_state",
            "created_at",
        }
        assert expected_readonly.issubset(set(self.admin.readonly_fields))

    def test_admin_site_accessible_for_superuser(self):
        admin_user = AdminUserFactory()
        client = __import__("django.test", fromlist=["Client"]).Client()
        client.force_login(admin_user)
        response = client.get("/admin/core/adminauditlog/")
        assert response.status_code == 200

    def test_admin_site_denied_for_regular_user(self):
        user = UserFactory()
        client = __import__("django.test", fromlist=["Client"]).Client()
        client.force_login(user)
        response = client.get("/admin/core/adminauditlog/")
        assert response.status_code in (302, 403)

    def test_admin_list_filter_by_action(self):
        assert "action" in self.admin.list_filter

    def test_admin_list_filter_by_target_type(self):
        assert "target_type" in self.admin.list_filter
