from __future__ import annotations

import os

from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("config")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
app.conf.task_routes = {
    "apps.scraper.tasks.ingest_noon_category": {"queue": "ingest_noon"},
    "apps.ai_assistant.tasks.cleanup_assistant_conversations": {"queue": "default"},
    "apps.ai_assistant.tasks.generate_ai_response_task": {"queue": "default"},
}

app.conf.beat_schedule = {
    "run-scrapy-cycle-every-2h": {
        "task": "apps.scraper.tasks.run_scrapy_cycle",
        "schedule": crontab(minute=0, hour="*/2"),
    },
    "deactivate-expired-deals-every-15-min": {
        "task": "apps.scraper.tasks.deactivate_expired_deals_task",
        "schedule": crontab(minute="*/15"),
    },
    "check-price-alerts-hourly": {
        "task": "apps.scraper.tasks.check_price_alerts",
        "schedule": crontab(minute=0),
    },
    "post-telegram-deals-hourly": {
        "task": "apps.scraper.tasks.post_telegram_deals",
        "schedule": crontab(minute=15),
    },
    "ingest-noon-all-categories": {
        "task": "apps.scraper.tasks.ingest_noon_category",
        "schedule": crontab(minute=0, hour="*/3"),
        "kwargs": {"category_slug": "all"},
        "options": {"queue": "ingest_noon"},
    },
    "cleanup-assistant-conversations-daily": {
        "task": "apps.ai_assistant.tasks.cleanup_assistant_conversations",
        "schedule": crontab(minute=0, hour=3),
    },
}
