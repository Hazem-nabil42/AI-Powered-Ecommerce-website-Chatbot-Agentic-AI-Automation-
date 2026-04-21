"""Unit tests for Django Admin actions (US5, US6)."""

import pytest
from django.contrib.auth import get_user_model
from django.test import RequestFactory

from apps.core.admin import AdminAuditLogAdmin
from apps.core.models import AdminAuditLog
from apps.scraper.admin import IngestionRunAdmin, ReviewQueueAdmin
from apps.scraper.models import IngestionRun, ReviewQueue

User = get_user_model()


@pytest.fixture
def admin_user(db):
    return User.objects.create_superuser(
        username="admin",
        email="admin@example.com",
        password="AdminPass123!",
    )


@pytest.fixture
def regular_user(db):
    return User.objects.create_user(
        username="regular",
        email="regular@example.com",
        password="RegularPass123!",
    )


@pytest.fixture
def ingestion_run(db):
    return IngestionRun.objects.create(
        source="amazon",
        category_slug="electronics",
        status=IngestionRun.STATUS_SUCCESS,
    )


@pytest.fixture
def review_item(db, ingestion_run):
    return ReviewQueue.objects.create(
        run=ingestion_run,
        platform="amazon",
        source_product_id="B001",
        reason_code="price_anomaly",
        reason_detail="Price dropped by 90%",
        status=ReviewQueue.STATUS_PENDING,
    )


@pytest.fixture
def request_factory():
    return RequestFactory()


# T052: ReviewQueue approve action creates AdminAuditLog
class TestReviewQueueApproveAction:
    def test_approve_creates_audit_log(self, admin_user, review_item, request_factory):
        admin_instance = ReviewQueueAdmin(ReviewQueue, None)
        request = request_factory.post("/admin/")
        request.user = admin_user

        queryset = ReviewQueue.objects.filter(pk=review_item.pk)
        admin_instance.approve_selected(request, queryset)

        review_item.refresh_from_db()
        assert review_item.status == ReviewQueue.STATUS_APPROVED

        assert AdminAuditLog.objects.count() == 1
        log = AdminAuditLog.objects.first()
        assert log.actor == admin_user
        assert log.action == "approve"
        assert log.target_type == "ReviewQueue"
        assert log.target_id == str(review_item.id)
        assert log.before_state == {"status": "pending"}
        assert log.after_state == {"status": "approved"}


# T053: ReviewQueue reject action creates AdminAuditLog
class TestReviewQueueRejectAction:
    def test_reject_creates_audit_log(self, admin_user, review_item, request_factory):
        admin_instance = ReviewQueueAdmin(ReviewQueue, None)
        request = request_factory.post("/admin/")
        request.user = admin_user

        queryset = ReviewQueue.objects.filter(pk=review_item.pk)
        admin_instance.reject_selected(request, queryset)

        review_item.refresh_from_db()
        assert review_item.status == ReviewQueue.STATUS_REJECTED

        assert AdminAuditLog.objects.count() == 1
        log = AdminAuditLog.objects.first()
        assert log.action == "reject"
        assert log.after_state == {"status": "rejected"}


# T054: Non-admin cannot access Django Admin
class TestAdminAccess:
    def test_non_admin_cannot_access_admin(self, regular_user):
        from django.test import Client
        client = Client()
        client.force_login(regular_user)
        resp = client.get("/admin/")
        assert resp.status_code == 302  # Redirects to admin login


# T056: IngestionRun admin is read-only
class TestIngestionRunAdmin:
    def test_no_add_permission(self, request_factory, admin_user):
        admin_instance = IngestionRunAdmin(IngestionRun, None)
        request = request_factory.get("/admin/")
        request.user = admin_user
        assert admin_instance.has_add_permission(request) is False

    def test_no_change_permission(self, request_factory, admin_user):
        admin_instance = IngestionRunAdmin(IngestionRun, None)
        request = request_factory.get("/admin/")
        request.user = admin_user
        assert admin_instance.has_change_permission(request) is False

    def test_no_delete_permission(self, request_factory, admin_user):
        admin_instance = IngestionRunAdmin(IngestionRun, None)
        request = request_factory.get("/admin/")
        request.user = admin_user
        assert admin_instance.has_delete_permission(request) is False


# T057: IngestionRun list_filter by status
class TestIngestionRunFilter:
    def test_list_filter_includes_status(self):
        admin_instance = IngestionRunAdmin(IngestionRun, None)
        assert "status" in admin_instance.list_filter
        assert "source" in admin_instance.list_filter
