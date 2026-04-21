from __future__ import annotations

import pytest

from apps.scraper.models import IngestionRun, ReviewQueue
from apps.scraper.tasks import _record_noon_block_signal, _reset_noon_block_signals, _send_noon_run_review_alerts


@pytest.mark.django_db
def test_send_noon_run_review_alerts_emits_schema_drift_notice(monkeypatch) -> None:
    run = IngestionRun.objects.create(source="noon", category_slug="electronics", status=IngestionRun.STATUS_RUNNING)
    ReviewQueue.objects.create(
        run=run,
        platform="noon",
        source_product_id=None,
        reason_code="SCHEMA_DRIFT",
        reason_detail="SCHEMA_DRIFT",
        payload_json={"category_slug": "electronics"},
    )

    events = []
    monkeypatch.setattr("apps.scraper.tasks._send_noon_operator_alert", lambda event_type, category_slug, message: events.append((event_type, category_slug, message)))

    _send_noon_run_review_alerts(run, "electronics")

    assert events == [
        (
            "SCHEMA_DRIFT",
            "electronics",
            "Structured data extraction returned no Noon hits. Recommended action: inspect self.__next_f.push payloads and parser markers.",
        )
    ]


def test_record_noon_block_signal_emits_consecutive_alert_after_third_block(monkeypatch) -> None:
    events = []
    monkeypatch.setattr("apps.scraper.tasks._send_noon_operator_alert", lambda event_type, category_slug, message: events.append((event_type, category_slug, message)))

    _reset_noon_block_signals()
    _record_noon_block_signal("electronics", "blocked once")
    _record_noon_block_signal("electronics", "blocked twice")
    count = _record_noon_block_signal("electronics", "blocked thrice")

    assert count == 3
    assert [event[0] for event in events] == ["BLOCK_DETECTED", "BLOCK_DETECTED", "BLOCK_DETECTED", "CONSECUTIVE_BLOCKS"]