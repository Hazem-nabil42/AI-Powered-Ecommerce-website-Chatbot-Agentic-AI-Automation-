"""
T236 — Admin audit logging tests.

Tests for AdminAuditLog model:
- Audit log created with correct fields
- actor can be null (SET_NULL on user delete)
- before_state and after_state stored as JSON
- created_at auto-set
- Multiple audit logs queryable by action/target_type
- Factory creates correct records
"""

from __future__ import annotations

import pytest

from apps.core.models import AdminAuditLog
from tests.factories import AdminAuditLogFactory, AdminUserFactory


pytestmark = pytest.mark.django_db


class TestAdminAuditLogModel:
    def test_creates_with_required_fields(self):
        log = AdminAuditLogFactory(
            action="approve",
            target_type="ReviewQueue",
            target_id="42",
        )
        assert log.action == "approve"
        assert log.target_type == "ReviewQueue"
        assert log.target_id == "42"

    def test_actor_stored(self):
        admin = AdminUserFactory()
        log = AdminAuditLogFactory(actor=admin)
        log.refresh_from_db()
        assert log.actor_id == admin.id

    def test_actor_null_allowed(self):
        log = AdminAuditLogFactory(actor=None)
        log.refresh_from_db()
        assert log.actor is None

    def test_actor_set_null_on_user_delete(self):
        admin = AdminUserFactory()
        log = AdminAuditLogFactory(actor=admin)
        admin.delete()
        log.refresh_from_db()
        assert log.actor is None

    def test_before_state_stored_as_json(self):
        before = {"status": "pending", "price": 1999}
        log = AdminAuditLogFactory(before_state=before)
        log.refresh_from_db()
        assert log.before_state["status"] == "pending"
        assert log.before_state["price"] == 1999

    def test_after_state_stored_as_json(self):
        after = {"status": "approved", "price": 1999}
        log = AdminAuditLogFactory(after_state=after)
        log.refresh_from_db()
        assert log.after_state["status"] == "approved"

    def test_before_after_state_can_be_null(self):
        log = AdminAuditLogFactory(before_state=None, after_state=None)
        log.refresh_from_db()
        assert log.before_state is None
        assert log.after_state is None

    def test_created_at_auto_set(self):
        log = AdminAuditLogFactory()
        assert log.created_at is not None

    def test_filter_by_action(self):
        AdminAuditLogFactory(action="approve")
        AdminAuditLogFactory(action="reject")
        AdminAuditLogFactory(action="approve")
        assert AdminAuditLog.objects.filter(action="approve").count() == 2

    def test_filter_by_target_type(self):
        AdminAuditLogFactory(target_type="ReviewQueue")
        AdminAuditLogFactory(target_type="Product")
        assert AdminAuditLog.objects.filter(target_type="ReviewQueue").count() == 1

    def test_filter_by_actor(self):
        admin_a = AdminUserFactory()
        admin_b = AdminUserFactory()
        AdminAuditLogFactory(actor=admin_a)
        AdminAuditLogFactory(actor=admin_a)
        AdminAuditLogFactory(actor=admin_b)
        assert AdminAuditLog.objects.filter(actor=admin_a).count() == 2

    def test_ordering_recent_first(self):
        log1 = AdminAuditLogFactory()
        log2 = AdminAuditLogFactory()
        logs = list(AdminAuditLog.objects.order_by("-created_at"))
        assert logs[0].id == log2.id  # More recent created last

    def test_target_id_is_string(self):
        log = AdminAuditLogFactory(target_id="99")
        assert isinstance(log.target_id, str)

    def test_multiple_logs_for_same_target(self):
        AdminAuditLogFactory.create_batch(3, target_type="ReviewQueue", target_id="10")
        assert (
            AdminAuditLog.objects.filter(
                target_type="ReviewQueue", target_id="10"
            ).count()
            == 3
        )


class TestAdminAuditLogIntegration:
    def test_audit_log_written_via_factory(self):
        """Verify the factory builds valid persisted records."""
        before = {"count": 0}
        after = {"count": 1}
        log = AdminAuditLogFactory(
            action="bulk_approve",
            target_type="IngestionRun",
            target_id="7",
            before_state=before,
            after_state=after,
        )
        assert AdminAuditLog.objects.filter(pk=log.pk).exists()
        refreshed = AdminAuditLog.objects.get(pk=log.pk)
        assert refreshed.before_state == before
        assert refreshed.after_state == after
