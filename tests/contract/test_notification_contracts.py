"""Contract tests: validate fixture payloads against JSON schemas."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from apps.scraper.orchestration.notification_contracts import (
    validate_alert_event,
    validate_telegram_event,
)


class TestAlertNotificationEventContract:
    """Validate alert-notification-event.schema.json."""

    def _valid_payload(self, **overrides: object) -> dict:
        base = {
            "alert_id": 1,
            "user_id": 10,
            "product_id": 100,
            "current_price_halala": 5000,
            "target_price_halala": 6000,
            "language_code": "ar",
            "channel": "email",
            "status": "sent",
            "retry_count": 0,
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
        }
        base.update(overrides)
        return base

    def test_valid_payload_passes(self) -> None:
        errors = validate_alert_event(self._valid_payload())
        assert errors == []

    def test_valid_payload_with_error_message(self) -> None:
        errors = validate_alert_event(
            self._valid_payload(status="failed", error_message="SMTP timeout")
        )
        assert errors == []

    def test_valid_payload_null_error_message(self) -> None:
        errors = validate_alert_event(
            self._valid_payload(error_message=None)
        )
        assert errors == []

    @pytest.mark.parametrize(
        "field",
        [
            "alert_id",
            "user_id",
            "product_id",
            "current_price_halala",
            "target_price_halala",
            "language_code",
            "channel",
            "status",
            "retry_count",
            "evaluated_at",
        ],
    )
    def test_missing_required_field_fails(self, field: str) -> None:
        payload = self._valid_payload()
        del payload[field]
        errors = validate_alert_event(payload)
        assert len(errors) > 0

    def test_wrong_language_code_fails(self) -> None:
        errors = validate_alert_event(self._valid_payload(language_code="en"))
        assert len(errors) > 0

    def test_invalid_channel_fails(self) -> None:
        errors = validate_alert_event(self._valid_payload(channel="sms"))
        assert len(errors) > 0

    def test_retry_count_exceeds_max_fails(self) -> None:
        errors = validate_alert_event(self._valid_payload(retry_count=4))
        assert len(errors) > 0

    def test_extra_field_fails(self) -> None:
        errors = validate_alert_event(self._valid_payload(extra_field="bad"))
        assert len(errors) > 0


class TestTelegramDealPostContract:
    """Validate telegram-deal-post.schema.json."""

    def _valid_payload(self, **overrides: object) -> dict:
        base = {
            "product_id": 100,
            "deal_status": "active_deal",
            "price_current_halala": 5000,
            "price_original_halala": 10000,
            "discount_percentage": 50,
            "status": "posted",
            "retry_count": 0,
            "published_at": datetime.now(timezone.utc).isoformat(),
        }
        base.update(overrides)
        return base

    def test_valid_payload_passes(self) -> None:
        errors = validate_telegram_event(self._valid_payload())
        assert errors == []

    def test_valid_payload_with_null_original_price(self) -> None:
        errors = validate_telegram_event(
            self._valid_payload(price_original_halala=None)
        )
        assert errors == []

    def test_valid_payload_with_error_message(self) -> None:
        errors = validate_telegram_event(
            self._valid_payload(status="failed", error_message="API error")
        )
        assert errors == []

    @pytest.mark.parametrize(
        "field",
        [
            "product_id",
            "deal_status",
            "price_current_halala",
            "price_original_halala",
            "discount_percentage",
            "status",
            "retry_count",
            "published_at",
        ],
    )
    def test_missing_required_field_fails(self, field: str) -> None:
        payload = self._valid_payload()
        del payload[field]
        errors = validate_telegram_event(payload)
        assert len(errors) > 0

    def test_wrong_deal_status_fails(self) -> None:
        errors = validate_telegram_event(
            self._valid_payload(deal_status="expired")
        )
        assert len(errors) > 0

    def test_invalid_status_fails(self) -> None:
        errors = validate_telegram_event(
            self._valid_payload(status="sent")
        )
        assert len(errors) > 0

    def test_retry_count_exceeds_max_fails(self) -> None:
        errors = validate_telegram_event(self._valid_payload(retry_count=4))
        assert len(errors) > 0

    def test_discount_exceeds_100_fails(self) -> None:
        errors = validate_telegram_event(
            self._valid_payload(discount_percentage=101)
        )
        assert len(errors) > 0

    def test_extra_field_fails(self) -> None:
        errors = validate_telegram_event(
            self._valid_payload(unexpected="value")
        )
        assert len(errors) > 0
