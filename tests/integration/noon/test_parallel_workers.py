from __future__ import annotations

from apps.scraper.tasks import ingest_noon_category, run_scrapy_cycle


def test_noon_and_amazon_tasks_can_be_dispatched_independently(monkeypatch) -> None:
    noon_calls = []
    amazon_calls = []

    monkeypatch.setattr(ingest_noon_category, "apply_async", lambda **kwargs: noon_calls.append(kwargs) or type("Job", (), {"id": "noon-job"})())
    monkeypatch.setattr(run_scrapy_cycle, "delay", lambda: amazon_calls.append("amazon") or type("Job", (), {"id": "amazon-job"})())

    noon_result = ingest_noon_category("all")
    amazon_result = run_scrapy_cycle.delay()

    assert noon_result["queued"] == 14
    assert len(noon_calls) == 14
    assert all("countdown" not in call for call in noon_calls)
    assert amazon_result.id == "amazon-job"
    assert amazon_calls == ["amazon"]