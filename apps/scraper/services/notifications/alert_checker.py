from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime

from django.utils import timezone

from apps.analytics.models import NotificationDispatchLog, NotificationRunMetrics
from apps.core.models import Product, UserProductAlert

logger = logging.getLogger(__name__)


@dataclass
class AlertEvaluationResult:
    """Result of evaluating a single user price alert."""

    alert_id: int
    user_id: int
    product_id: int
    current_price_halala: int | None
    target_price_halala: int
    qualifies: bool
    reason_code: str
    evaluated_at: datetime


class AlertChecker:
    """Evaluates active user price alerts against current product prices.

    Scans all active alerts, checks if current_price < target_price,
    and respects one-time-per-alert notification policy via idempotency checks.
    """

    def evaluate_alerts(self) -> list[AlertEvaluationResult]:
        """Evaluate all active alerts and return evaluation results.

        Only active alerts are evaluated. Alerts that have already been
        successfully notified are excluded from qualification.
        """
        now = timezone.now()
        results: list[AlertEvaluationResult] = []

        active_alerts = (
            UserProductAlert.objects
            .filter(is_active=True)
            .select_related("product", "user")
        )

        # Bulk pre-fetch notified alert IDs to avoid O(N) queries in the loop
        notified_ids = set(
            NotificationDispatchLog.objects
            .filter(
                channel=NotificationDispatchLog.CHANNEL_EMAIL,
                status=NotificationDispatchLog.STATUS_SENT,
            )
            .values_list("alert_id", flat=True)
        )

        for alert in active_alerts:
            result = self._evaluate_single(alert, now, notified_ids)
            results.append(result)

        logger.info(
            "alert_checker.evaluation_complete",
            extra={
                "platform": "-",
                "category": "-",
                "product_id": "-",
                "processed_count": str(len(results)),
                "run_id": "-",
            },
        )
        return results

    def _evaluate_single(self, alert: UserProductAlert, now: datetime, notified_ids: set[int]) -> AlertEvaluationResult:
        """Evaluate a single alert against its product's current price."""
        product: Product = alert.product

        # Check idempotency — already notified?
        if alert.id in notified_ids:
            return AlertEvaluationResult(
                alert_id=alert.id,
                user_id=alert.user_id,
                product_id=product.id,
                current_price_halala=product.price_current,
                target_price_halala=alert.target_price,
                qualifies=False,
                reason_code="ALREADY_NOTIFIED",
                evaluated_at=now,
            )

        # Threshold check: current_price < target_price
        if product.price_current < alert.target_price:
            return AlertEvaluationResult(
                alert_id=alert.id,
                user_id=alert.user_id,
                product_id=product.id,
                current_price_halala=product.price_current,
                target_price_halala=alert.target_price,
                qualifies=True,
                reason_code="QUALIFIED",
                evaluated_at=now,
            )

        return AlertEvaluationResult(
            alert_id=alert.id,
            user_id=alert.user_id,
            product_id=product.id,
            current_price_halala=product.price_current,
            target_price_halala=alert.target_price,
            qualifies=False,
            reason_code="PRICE_NOT_BELOW_TARGET",
            evaluated_at=now,
        )

    def run_and_record_metrics(self) -> tuple[list[AlertEvaluationResult], NotificationRunMetrics]:
        """Run alert evaluation and persist run-level metrics."""
        started_at = timezone.now()
        results = self.evaluate_alerts()

        triggered = [r for r in results if r.qualifies]

        metrics = NotificationRunMetrics.objects.create(
            run_type="alert_check",
            started_at=started_at,
            completed_at=timezone.now(),
            alerts_evaluated=len(results),
            alerts_triggered=len(triggered),
        )

        logger.info(
            "alert_checker.metrics_recorded",
            extra={
                "run_id": str(metrics.id),
                "platform": "-",
                "category": "-",
                "product_id": "-",
                "processed_count": str(len(results)),
            },
        )
        return results, metrics
