from __future__ import annotations

import logging
import os
import subprocess
import sys
import time
from pathlib import Path

from celery import shared_task
from django.core.mail import send_mail
from django.utils import timezone

from apps.core.exceptions import BlockDetectedError, CollectionError
from apps.scraper.models import IngestionRun, ReviewQueue
from apps.scraper.services.deal_lifecycle import deactivate_expired_deals_logic

logger = logging.getLogger(__name__)

# Overlap detection is in-process state. This is correct for the current
# single-worker deployment model but would need a distributed lock for
# multi-worker Celery deployments.
_active_process: subprocess.Popen[str] | None = None
_noon_active = False
_noon_consecutive_blocks = 0


@shared_task(name="apps.scraper.tasks.deactivate_expired_deals_task")
def deactivate_expired_deals_task() -> int:
    logger.info("deactivate_expired_deals_task.started")
    updated = deactivate_expired_deals_logic()
    logger.info(
        "deactivate_expired_deals_task.completed", extra={"updated_count": str(updated)}
    )
    return updated


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=300,
    max_retries=5,
    name="apps.scraper.tasks.sync_platform_category",
)
def sync_platform_category(self, platform: str, category_slug: str) -> dict:
    from apps.scraper.orchestration.normalizer import ProductNormalizer
    from apps.scraper.orchestration.pipeline import OrchestrationPipeline
    from apps.scraper.orchestration.publisher import DBPublisher
    from apps.scraper.orchestration.registry import default_registry
    from apps.scraper.orchestration.validator import PayloadValidator
    from apps.scraper.plugins.amazon import register_plugin
    from apps.scraper.plugins.amazon.fetcher import ScraplingFetcher

    register_plugin()
    run = IngestionRun.objects.create(
        source=platform, category_slug=category_slug, status=IngestionRun.STATUS_RUNNING
    )
    logger.info(
        "sync_platform_category.started",
        extra={"run_id": str(run.id), "platform": platform, "category": category_slug},
    )
    try:
        entry = default_registry.resolve(platform)
        collector = entry.collector_cls(fetcher=ScraplingFetcher(), run=run)
        raw_products = collector.collect_category(category_slug, max_pages=5)
        pipeline = OrchestrationPipeline(
            normalizer=ProductNormalizer(),
            validator=PayloadValidator(
                "apps/scraper/schemas/scraper-product.schema.json"
            ),
            publisher=DBPublisher(),
        )
        summary = pipeline.run(raw_products, run=run)
        run.status = (
            IngestionRun.STATUS_PARTIAL
            if summary["failed"]
            else IngestionRun.STATUS_SUCCESS
        )
        run.stats_json = summary
        run.finished_at = timezone.now()
        run.save(update_fields=["status", "stats_json", "finished_at"])
        logger.info(
            "sync_platform_category.completed",
            extra={
                "run_id": str(run.id),
                "platform": platform,
                "category": category_slug,
                "processed_count": str(summary.get("processed", 0)),
            },
        )
        return summary
    except Exception as exc:
        run.status = IngestionRun.STATUS_FAILED
        run.finished_at = timezone.now()
        run.save(update_fields=["status", "finished_at"])
        logger.exception(
            "sync_platform_category.failed",
            extra={
                "run_id": str(run.id),
                "platform": platform,
                "category": category_slug,
                "retry_count": str(self.request.retries),
            },
        )
        logger.warning(
            "sync_platform_category.retry_scheduled",
            extra={
                "run_id": str(run.id),
                "platform": platform,
                "category": category_slug,
                "dead_letter_reason": str(
                    getattr(exc, "__class__", type(exc)).__name__
                ),
            },
        )

        if self.request.retries >= self.max_retries:
            ReviewQueue.objects.create(
                run=run,
                platform=platform,
                source_product_id=None,
                reason_code="DEAD_LETTER_MAX_RETRIES",
                reason_detail=str(exc),
                payload_json={
                    "platform": platform,
                    "category_slug": category_slug,
                    "retries": self.request.retries,
                },
            )
            logger.error(
                "sync_platform_category.dead_lettered",
                extra={
                    "run_id": str(run.id),
                    "platform": platform,
                    "category": category_slug,
                },
            )
        raise


def _latest_running_run() -> IngestionRun | None:
    return (
        IngestionRun.objects.filter(source="amazon", status=IngestionRun.STATUS_RUNNING)
        .order_by("-started_at")
        .first()
    )


def _mark_overlap_failure() -> int | None:
    run = _latest_running_run()
    if run is None:
        return None

    stats = dict(run.stats_json or {})
    stats["killed_by"] = "overlap"
    run.status = IngestionRun.STATUS_FAILED
    run.finished_at = timezone.now()
    run.stats_json = stats
    run.save(update_fields=["status", "finished_at", "stats_json"])
    return run.id


def _terminate_active_process() -> tuple[bool, int | None]:
    """Terminate the active crawl subprocess.

    On Linux, terminate maps to SIGTERM and kill maps to SIGKILL.
    On Windows, both use TerminateProcess, so there is no graceful phase.
    The 10-second wait preserves graceful cleanup on Linux deployments.
    """
    global _active_process
    if _active_process is None or _active_process.poll() is not None:
        _active_process = None
        return False, None

    _active_process.terminate()
    try:
        _active_process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        _active_process.kill()
        _active_process.wait(timeout=10)

    run_id = _mark_overlap_failure()
    _active_process = None
    return True, run_id


@shared_task(name="apps.scraper.tasks.run_scrapy_cycle")
def run_scrapy_cycle() -> dict:
    global _active_process

    overlap_killed, run_id = _terminate_active_process()
    script_path = Path(__file__).resolve().parent / "engine" / "_crawl_once.py"
    repo_root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    # Inherit DJANGO_SETTINGS_MODULE from the worker environment when present.
    # Falling back to dev is only for local development.
    env.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

    _active_process = subprocess.Popen(
        [sys.executable, str(script_path)],
        cwd=str(repo_root),
        env=env,
        text=True,
    )
    logger.info(
        "run_scrapy_cycle.started",
        extra={
            "pid": str(_active_process.pid),
            "overlap_killed": str(overlap_killed),
            "overlap_run_id": str(run_id or ""),
        },
    )
    return {
        "pid": _active_process.pid,
        "overlap_killed": overlap_killed,
        "killed_run_id": run_id,
    }


@shared_task(name="apps.scraper.tasks.run_scheduled_sync")
def run_scheduled_sync() -> dict:
    logger.info(
        "run_scheduled_sync.started", extra={"platform": "amazon", "category": "all"}
    )
    job = run_scrapy_cycle.delay()
    logger.info(
        "run_scheduled_sync.completed",
        extra={"platform": "amazon", "category": "all", "job_id": job.id},
    )
    return {"queued": 1, "job_ids": [job.id]}


def _send_noon_operator_alert(
    event_type: str, category_slug: str, message: str
) -> None:
    recipient = os.environ.get("NOON_ALERT_EMAIL")
    if not recipient:
        return
    send_mail(
        subject=f"[Noon] {event_type}",
        message=f"Category: {category_slug}\nTimestamp: {timezone.now().isoformat()}\n\n{message}",
        from_email=os.environ.get("DEFAULT_FROM_EMAIL", "noreply@example.com"),
        recipient_list=[recipient],
        fail_silently=True,
    )


def _record_noon_block_signal(category_slug: str, message: str) -> int:
    global _noon_consecutive_blocks

    _noon_consecutive_blocks += 1
    _send_noon_operator_alert("BLOCK_DETECTED", category_slug, message)
    if _noon_consecutive_blocks >= 3:
        _send_noon_operator_alert(
            "CONSECUTIVE_BLOCKS",
            category_slug,
            f"Detected {_noon_consecutive_blocks} consecutive Noon block signals. Recommended action: pause the worker and inspect the browser fingerprint or IP reputation.",
        )
    return _noon_consecutive_blocks


def _reset_noon_block_signals() -> None:
    global _noon_consecutive_blocks
    _noon_consecutive_blocks = 0


def _send_noon_run_review_alerts(run: IngestionRun, category_slug: str) -> None:
    if ReviewQueue.objects.filter(run=run, reason_code="SCHEMA_DRIFT").exists():
        _send_noon_operator_alert(
            "SCHEMA_DRIFT",
            category_slug,
            "Structured data extraction returned no Noon hits. Recommended action: inspect self.__next_f.push payloads and parser markers.",
        )


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=300,
    max_retries=3,
    name="apps.scraper.tasks.ingest_noon_category",
)
def ingest_noon_category(self, category_slug: str) -> dict:
    global _noon_active

    from apps.scraper.orchestration.normalizer import ProductNormalizer
    from apps.scraper.orchestration.pipeline import OrchestrationPipeline
    from apps.scraper.orchestration.publisher import DBPublisher
    from apps.scraper.orchestration.registry import default_registry
    from apps.scraper.orchestration.validator import PayloadValidator
    from apps.scraper.plugins.noon import register_plugin as register_noon_plugin
    from apps.scraper.plugins.noon.category_map import NOON_CATEGORY_MAP

    if category_slug == "all":
        job_ids: list[str] = []
        for slug in NOON_CATEGORY_MAP.keys():
            job = ingest_noon_category.apply_async(
                kwargs={"category_slug": slug}, queue="ingest_noon"
            )
            job_ids.append(job.id)
        return {
            "platform": "noon",
            "category_slug": "all",
            "queued": len(job_ids),
            "job_ids": job_ids,
            "skipped": False,
        }

    if _noon_active:
        return {"platform": "noon", "category_slug": category_slug, "skipped": True}

    _noon_active = True
    register_noon_plugin()
    started = time.perf_counter()
    run = IngestionRun.objects.create(
        source="noon", category_slug=category_slug, status=IngestionRun.STATUS_RUNNING
    )
    try:
        entry = default_registry.resolve("noon")
        collector = entry.collector_cls(run=run)
        raw_products = collector.collect_category(category_slug)
        pipeline = OrchestrationPipeline(
            normalizer=ProductNormalizer(),
            validator=PayloadValidator(
                "apps/scraper/schemas/scraper-product.schema.json"
            ),
            publisher=DBPublisher(),
        )
        summary = pipeline.run(raw_products, run=run)
        _send_noon_run_review_alerts(run, category_slug)
        _reset_noon_block_signals()
        run.status = (
            IngestionRun.STATUS_PARTIAL
            if summary["failed"]
            else IngestionRun.STATUS_SUCCESS
        )
        run.finished_at = timezone.now()
        run.stats_json = summary
        run.save(update_fields=["status", "finished_at", "stats_json"])
        duration_s = round(time.perf_counter() - started, 2)
        return {
            "platform": "noon",
            "category_slug": category_slug,
            "run_id": run.id,
            "processed": summary.get("processed", 0),
            "created": summary.get("created", 0),
            "updated": summary.get("updated", 0),
            "failed": summary.get("failed", 0),
            "skipped": summary.get("reviewed", 0),
            "status": run.status,
            "duration_s": duration_s,
        }
    except BlockDetectedError as exc:
        run.status = IngestionRun.STATUS_FAILED
        run.finished_at = timezone.now()
        run.stats_json = {"error": str(exc), "cooldown_seconds": 7200}
        run.save(update_fields=["status", "finished_at", "stats_json"])
        _record_noon_block_signal(category_slug, str(exc))
        raise self.retry(exc=exc, countdown=7200)
    except CollectionError as exc:
        run.status = IngestionRun.STATUS_FAILED
        run.finished_at = timezone.now()
        run.stats_json = {"error": str(exc)}
        run.save(update_fields=["status", "finished_at", "stats_json"])
        _reset_noon_block_signals()
        _send_noon_operator_alert("INGESTION_FAILURE", category_slug, str(exc))
        return {
            "platform": "noon",
            "category_slug": category_slug,
            "run_id": run.id,
            "processed": 0,
            "created": 0,
            "updated": 0,
            "failed": 1,
            "skipped": 0,
            "status": run.status,
            "duration_s": round(time.perf_counter() - started, 2),
        }
    except Exception as exc:
        run.status = IngestionRun.STATUS_FAILED
        run.finished_at = timezone.now()
        run.stats_json = {"error": str(exc)}
        run.save(update_fields=["status", "finished_at", "stats_json"])
        if self.request.retries >= self.max_retries:
            ReviewQueue.objects.create(
                run=run,
                platform="noon",
                source_product_id=None,
                reason_code="DEAD_LETTER_MAX_RETRIES",
                reason_detail=str(exc),
                payload_json={
                    "platform": "noon",
                    "category_slug": category_slug,
                    "retries": self.request.retries,
                },
            )
            _send_noon_operator_alert("INGESTION_FAILURE", category_slug, str(exc))
        raise
    finally:
        _noon_active = False


# ---------------------------------------------------------------------------
# Notification tasks
# ---------------------------------------------------------------------------


@shared_task(name="apps.scraper.tasks.check_price_alerts")
def check_price_alerts() -> dict:
    """Evaluate active user price alerts and trigger email notifications."""
    logger.info("check_price_alerts.started")
    try:
        from apps.scraper.services.notifications.alert_checker import AlertChecker

        checker = AlertChecker()
        results, metrics = checker.run_and_record_metrics()

        triggered = [r for r in results if r.qualifies]
        for result in triggered:
            send_alert_email.delay(result.alert_id)

        summary = {
            "evaluated": metrics.alerts_evaluated,
            "triggered": metrics.alerts_triggered,
            "run_id": metrics.id,
        }
        logger.info(
            "check_price_alerts.completed",
            extra={
                "run_id": str(metrics.id),
                "processed_count": str(metrics.alerts_evaluated),
            },
        )
        return summary
    except Exception:
        logger.exception("check_price_alerts.failed")
        return {"evaluated": 0, "triggered": 0, "error": "notification_task_failed"}


@shared_task(
    bind=True,
    name="apps.scraper.tasks.send_alert_email",
    autoretry_for=(Exception,),
    retry_backoff=60,
    retry_backoff_max=300,
    retry_jitter=True,
    max_retries=3,
)
def send_alert_email(self, alert_id: int) -> dict:
    """Send email notification for a single triggered alert."""
    logger.info("send_alert_email.started", extra={"product_id": str(alert_id)})
    from apps.scraper.services.notifications.email_notifier import EmailNotifier

    notifier = EmailNotifier()
    result = notifier.send_alert_notification(alert_id)

    logger.info(
        "send_alert_email.completed",
        extra={
            "product_id": str(alert_id),
            "run_id": "-",
            "retry_count": str(self.request.retries),
        },
    )
    return result


@shared_task(name="apps.scraper.tasks.post_telegram_deals")
def post_telegram_deals() -> dict:
    """Dispatcher: find high-quality unposted deals and enqueue individual tasks with rate limiting.

    Only deals with discount_percentage > 10 are dispatched (quality filter).
    """
    logger.info("post_telegram_deals.started")
    try:
        from django.db.models import Exists, OuterRef

        from apps.analytics.models import NotificationDispatchLog
        from apps.core.models import Product

        already_posted = NotificationDispatchLog.objects.filter(
            channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
            status=NotificationDispatchLog.STATUS_POSTED,
            product_id=OuterRef("id"),
        )

        # All active deals not yet posted
        unposted_active = Product.objects.filter(
            deal_status=Product.DEAL_ACTIVE
        ).exclude(Exists(already_posted))

        # Quality filter: only deals with > 10% discount
        qualifying = unposted_active.filter(discount_percentage__gt=10).order_by(
            "-discount_percentage"
        )[:30]  # Limit to top 30 per run to prevent queue floods
        below_threshold_count = unposted_active.exclude(
            discount_percentage__gt=10
        ).count()

        if below_threshold_count:
            logger.info(
                "post_telegram_deals.quality_filter",
                extra={"skipped_below_threshold": str(below_threshold_count)},
            )

        candidates = list(qualifying.values_list("id", flat=True))

        for i, product_id in enumerate(candidates):
            # 15-second gap between tasks to stay well within Telegram's rate limit and ease CPU load
            send_single_telegram_deal.apply_async(args=[product_id], countdown=i * 15)

        logger.info(
            "post_telegram_deals.completed",
            extra={
                "dispatched_count": str(len(candidates)),
                "skipped_below_threshold": str(below_threshold_count),
            },
        )
        return {
            "dispatched": len(candidates),
            "skipped_below_threshold": below_threshold_count,
        }
    except Exception:
        logger.exception("post_telegram_deals.failed")
        return {"dispatched": 0, "error": "dispatcher_task_failed"}


@shared_task(
    bind=True,
    name="apps.scraper.tasks.send_single_telegram_deal",
    max_retries=3,
    rate_limit="10/m",
)
def send_single_telegram_deal(self, product_id: int) -> dict:
    """Send a single active deal to Telegram with idempotency guard and retry."""
    import httpx
    from django.conf import settings

    from apps.analytics.models import NotificationDispatchLog
    from apps.core.models import Product
    from apps.scraper.services.notifications.idempotency import has_been_posted
    from apps.scraper.services.notifications.telegram_publisher import TelegramPublisher
    from apps.scraper.services.notifications.n8n_webhook import N8nNotifier

    logger.info(
        "send_single_telegram_deal.started", extra={"product_id": str(product_id)}
    )

    # Check credentials upfront - fail immediately without retrying if missing
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHANNEL_ID:
        logger.warning(
            "send_single_telegram_deal.credentials_missing",
            extra={"product_id": str(product_id)},
        )
        return {"product_id": product_id, "status": "skipped_no_credentials"}

    # Idempotency: skip if already posted (guards against duplicate dispatch on retry)
    if has_been_posted(product_id):
        logger.info(
            "send_single_telegram_deal.already_posted",
            extra={"product_id": str(product_id)},
        )
        return {"product_id": product_id, "status": "already_posted"}

    try:
        product = Product.objects.get(pk=product_id)
    except Product.DoesNotExist:
        logger.warning(
            "send_single_telegram_deal.product_not_found",
            extra={"product_id": str(product_id)},
        )
        return {"product_id": product_id, "status": "product_not_found"}

    try:
        TelegramPublisher().send_deal(product)
        N8nNotifier().send_deal(product)
        logger.info(
            "send_single_telegram_deal.posted", extra={"product_id": str(product_id)}
        )
        return {"product_id": product_id, "status": "posted"}
    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code if exc.response is not None else None
        error_msg = str(exc)[:1000]
        if status_code in {400, 401, 403}:
            # Non-retryable config error — log and give up immediately
            NotificationDispatchLog.objects.create(
                channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
                product_id=product.id,
                status=NotificationDispatchLog.STATUS_FAILED,
                error_message=error_msg,
                payload_json={
                    "product_id": product_id,
                    "deal_status": product.deal_status,
                },
            )
            logger.error(
                "send_single_telegram_deal.config_error",
                extra={"product_id": str(product_id), "status_code": str(status_code)},
            )
            return {"product_id": product_id, "status": "failed_config_error"}
        # For 429 and transient 5xx errors: retry with exponential backoff
        if self.request.retries >= self.max_retries:
            NotificationDispatchLog.objects.create(
                channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
                product_id=product.id,
                status=NotificationDispatchLog.STATUS_FAILED,
                error_message=error_msg,
                payload_json={
                    "product_id": product_id,
                    "deal_status": product.deal_status,
                },
            )
        backoff = 60 * (2**self.request.retries)  # 60s, 120s, 240s
        raise self.retry(exc=exc, countdown=backoff)
    except Exception as exc:
        error_msg = str(exc)[:1000]
        if self.request.retries >= self.max_retries:
            NotificationDispatchLog.objects.create(
                channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
                product_id=product.id,
                status=NotificationDispatchLog.STATUS_FAILED,
                error_message=error_msg,
                payload_json={
                    "product_id": product_id,
                    "deal_status": product.deal_status,
                },
            )
            logger.error(
                "send_single_telegram_deal.max_retries_exceeded",
                extra={"product_id": str(product_id)},
            )
        backoff = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=backoff)
