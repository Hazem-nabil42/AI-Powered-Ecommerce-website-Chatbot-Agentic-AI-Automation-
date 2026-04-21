"""
T230 — Scraper ingestion model tests.

Tests for IngestionRun, IngestionRunItem, ReviewQueue models:
- IngestionRun created with correct default status
- IngestionRun status transitions
- IngestionRunItem links to run
- ReviewQueue pending by default
- ReviewQueue approves/rejects
- Multiple items per run
"""

from __future__ import annotations

import pytest

from apps.scraper.models import IngestionRun, IngestionRunItem, ReviewQueue
from tests.factories import (
    IngestionRunFactory,
    IngestionRunItemFactory,
    ReviewQueueFactory,
)


pytestmark = pytest.mark.django_db


class TestIngestionRunModel:
    def test_creates_with_running_status_by_default(self):
        run = IngestionRunFactory()
        assert run.status == IngestionRun.STATUS_RUNNING

    def test_can_transition_to_success(self):
        run = IngestionRunFactory()
        run.status = IngestionRun.STATUS_SUCCESS
        run.save(update_fields=["status"])
        run.refresh_from_db()
        assert run.status == IngestionRun.STATUS_SUCCESS

    def test_can_transition_to_failed(self):
        run = IngestionRunFactory()
        run.status = IngestionRun.STATUS_FAILED
        run.save(update_fields=["status"])
        run.refresh_from_db()
        assert run.status == IngestionRun.STATUS_FAILED

    def test_can_transition_to_partial_success(self):
        run = IngestionRunFactory()
        run.status = IngestionRun.STATUS_PARTIAL
        run.save(update_fields=["status"])
        run.refresh_from_db()
        assert run.status == IngestionRun.STATUS_PARTIAL

    def test_stats_json_defaults_to_empty_dict(self):
        run = IngestionRunFactory()
        assert run.stats_json == {}

    def test_stats_json_stores_summary(self):
        run = IngestionRunFactory(stats_json={"created": 10, "failed": 2})
        run.refresh_from_db()
        assert run.stats_json["created"] == 10
        assert run.stats_json["failed"] == 2

    def test_source_field_stores_platform_name(self):
        run = IngestionRunFactory(source="noon")
        assert run.source == "noon"

    def test_started_at_auto_set(self):
        run = IngestionRunFactory()
        assert run.started_at is not None

    def test_finished_at_null_by_default(self):
        run = IngestionRunFactory()
        assert run.finished_at is None


class TestIngestionRunItemModel:
    def test_links_to_parent_run(self):
        run = IngestionRunFactory()
        item = IngestionRunItemFactory(
            run=run, outcome=IngestionRunItem.OUTCOME_CREATED
        )
        assert item.run_id == run.id

    def test_created_outcome(self):
        item = IngestionRunItemFactory(outcome=IngestionRunItem.OUTCOME_CREATED)
        assert item.outcome == IngestionRunItem.OUTCOME_CREATED

    def test_updated_outcome(self):
        item = IngestionRunItemFactory(outcome=IngestionRunItem.OUTCOME_UPDATED)
        assert item.outcome == IngestionRunItem.OUTCOME_UPDATED

    def test_failed_outcome(self):
        item = IngestionRunItemFactory(outcome=IngestionRunItem.OUTCOME_FAILED)
        assert item.outcome == IngestionRunItem.OUTCOME_FAILED

    def test_skipped_outcome(self):
        item = IngestionRunItemFactory(outcome=IngestionRunItem.OUTCOME_SKIPPED)
        assert item.outcome == IngestionRunItem.OUTCOME_SKIPPED

    def test_multiple_items_per_run(self):
        run = IngestionRunFactory()
        IngestionRunItemFactory.create_batch(5, run=run)
        assert run.items.count() == 5

    def test_error_details_default_empty_dict(self):
        item = IngestionRunItemFactory()
        assert item.error_details == {}

    def test_source_product_id_nullable(self):
        item = IngestionRunItemFactory(source_product_id=None)
        item.refresh_from_db()
        assert item.source_product_id is None


class TestReviewQueueModel:
    def test_creates_with_pending_status(self):
        item = ReviewQueueFactory()
        assert item.status == ReviewQueue.STATUS_PENDING

    def test_can_approve(self):
        item = ReviewQueueFactory()
        item.status = ReviewQueue.STATUS_APPROVED
        item.save(update_fields=["status"])
        item.refresh_from_db()
        assert item.status == ReviewQueue.STATUS_APPROVED

    def test_can_reject(self):
        item = ReviewQueueFactory()
        item.status = ReviewQueue.STATUS_REJECTED
        item.save(update_fields=["status"])
        item.refresh_from_db()
        assert item.status == ReviewQueue.STATUS_REJECTED

    def test_links_to_ingestion_run(self):
        run = IngestionRunFactory()
        item = ReviewQueueFactory(run=run)
        assert item.run_id == run.id

    def test_run_null_allowed(self):
        item = ReviewQueueFactory(run=None)
        item.refresh_from_db()
        assert item.run is None

    def test_reason_code_stored(self):
        item = ReviewQueueFactory(reason_code="SCHEMA_DRIFT")
        assert item.reason_code == "SCHEMA_DRIFT"

    def test_payload_json_stored(self):
        payload = {"platform": "amazon", "category_slug": "electronics"}
        item = ReviewQueueFactory(payload_json=payload)
        item.refresh_from_db()
        assert item.payload_json == payload

    def test_review_items_related_name(self):
        run = IngestionRunFactory()
        ReviewQueueFactory.create_batch(3, run=run)
        assert run.review_items.count() == 3
