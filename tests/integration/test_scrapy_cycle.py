from __future__ import annotations

import subprocess

import pytest
from django.utils import timezone

from apps.core.models import Category, PriceHistory, Product
from apps.scraper.engine.pipeline import DjangoORMPipeline
from apps.scraper.models import IngestionRun
from apps.scraper import tasks as scraper_tasks


class FakeProcess:
    def __init__(self, pid: int, *, alive: bool = True, wait_timeout: bool = False):
        self.pid = pid
        self.alive = alive
        self.wait_timeout = wait_timeout
        self.terminated = False
        self.killed = False

    def poll(self):
        return None if self.alive else 0

    def terminate(self):
        self.terminated = True
        if not self.wait_timeout:
            self.alive = False

    def wait(self, timeout=None):
        if self.wait_timeout and self.alive:
            raise subprocess.TimeoutExpired(cmd="crawl", timeout=timeout)
        self.alive = False
        return 0

    def kill(self):
        self.killed = True
        self.alive = False


class _Stats:
    @staticmethod
    def get_value(key: str, default=None):
        if key == "finish_reason":
            return "finished"
        return default


class _Crawler:
    stats = _Stats()


class _Spider:
    crawler = _Crawler()


def sample_item(asin: str) -> dict:
    return {
        "asin": asin,
        "title": f"منتج {asin}",
        "product_url": f"https://www.amazon.sa/dp/{asin}",
        "image_url": "https://example.com/image.jpg",
        "current_price": "99.99",
        "currency": "SAR",
        "list_price": "129.99",
        "rating": "4.1",
        "review_count": "40",
        "badge_label": "Deal",
        "badge_text": "Flash",
        "stock_status": "In stock",
        "coupon_text": "",
        "is_sponsored": False,
        "delivery_info": "غدًا",
        "category": "electronics",
        "category_slug": "electronics",
        "category_name_ar": "إلكترونيات",
        "page_number": 1,
        "scraped_at": "2026-03-22T12:00:00+00:00",
    }


@pytest.mark.django_db
def test_run_scrapy_cycle_kills_overlapping_process(monkeypatch) -> None:
    first = FakeProcess(111, alive=True, wait_timeout=True)
    second = FakeProcess(222, alive=True)
    popen_calls = []

    def fake_popen(*args, **kwargs):
        popen_calls.append((args, kwargs))
        return second

    monkeypatch.setattr(scraper_tasks, "_active_process", first)
    monkeypatch.setattr(scraper_tasks.subprocess, "Popen", fake_popen)

    run = IngestionRun.objects.create(
        source="amazon",
        category_slug="all",
        status=IngestionRun.STATUS_RUNNING,
        started_at=timezone.now(),
    )

    result = scraper_tasks.run_scrapy_cycle()
    run.refresh_from_db()

    assert first.terminated is True
    assert first.killed is True
    assert result["overlap_killed"] is True
    assert result["pid"] == 222
    assert run.status == IngestionRun.STATUS_FAILED
    assert run.stats_json["killed_by"] == "overlap"
    assert popen_calls


@pytest.mark.django_db
@pytest.mark.asyncio
async def test_cycle_persists_items_processed_before_failure() -> None:
    Category.objects.create(name_ar="إلكترونيات", slug="electronics")
    pipeline = DjangoORMPipeline()
    spider = _Spider()

    await pipeline.open_spider(spider)
    await pipeline.process_item(sample_item("B000000001"), spider)
    await pipeline.process_item(sample_item("B000000002"), spider)

    with pytest.raises(RuntimeError):
        raise RuntimeError("simulated subprocess crash")

    assert Product.objects.filter(platform="amazon").count() == 2
    assert PriceHistory.objects.count() == 2


def test_run_scheduled_sync_queues_single_cycle(monkeypatch) -> None:
    class Job:
        id = "job-123"

    monkeypatch.setattr(scraper_tasks.run_scrapy_cycle, "delay", lambda: Job())

    result = scraper_tasks.run_scheduled_sync()

    assert result == {"queued": 1, "job_ids": ["job-123"]}