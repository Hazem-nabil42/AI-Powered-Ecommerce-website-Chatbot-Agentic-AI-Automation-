from __future__ import annotations

import pytest

from apps.core.exceptions import BlockDetectedError
from apps.scraper.plugins.noon.collector import NoonCollector


class _FakeMouse:
    async def move(self, x: int, y: int, steps: int = 1) -> None:
        return None

    async def wheel(self, delta_x: int, delta_y: int) -> None:
        return None


class _FakePage:
    def __init__(self, context, html: str = "<html></html>") -> None:
        self.context = context
        self._html = html
        self.mouse = _FakeMouse()
        self.response_status = 200

    async def goto(self, url: str, wait_until: str = "domcontentloaded", timeout: int = 30000) -> None:
        return type("Response", (), {"status": self.response_status})()

    async def content(self) -> str:
        return self._html

    async def evaluate(self, script: str, current_slug: str):
        return [f"{current_slug}/phones"]


class _FakeContext:
    def __init__(self) -> None:
        self.closed = False
        self.page = _FakePage(self)

    async def new_page(self):
        return self.page

    async def close(self) -> None:
        self.closed = True


class _FakeBrowser:
    def __init__(self) -> None:
        self.contexts: list[_FakeContext] = []

    async def new_context(self, **kwargs):
        context = _FakeContext()
        self.contexts.append(context)
        return context


@pytest.mark.asyncio
async def test_collect_subcategory_recycles_browser_context(monkeypatch) -> None:
    collector = NoonCollector()
    browser = _FakeBrowser()
    first_context = await browser.new_context()
    first_page = await first_context.new_page()

    async def _noop(*args, **kwargs) -> None:
        return None

    monkeypatch.setattr(collector.parser, "parse_listing_page", lambda html: [{"sku": "SKU1", "name": "Arabic", "price": 10.0, "url": "/p/sku1"}])
    monkeypatch.setattr(
        collector.parser,
        "parse_product",
        lambda raw: {"source_product_id": raw["sku"], "title_ar": raw["name"], "price_original_sar": raw["price"], "price_current_sar": raw["price"], "source_url": raw["url"]},
    )
    monkeypatch.setattr(collector, "_apply_human_telemetry", _noop)
    monkeypatch.setattr(collector.delay_manager, "sleep_between_pages", _noop)
    monkeypatch.setattr(collector.micro_break, "maybe_take_micro_break", _noop)
    monkeypatch.setattr(collector.micro_break, "should_recycle_context", lambda: True)

    results, recycled_page, should_continue = await collector._collect_page(browser, first_page, "electronics", "electronics", 1)

    assert len(results) == 1
    assert first_context.closed is True
    assert recycled_page is not first_page
    assert len(browser.contexts) == 2
    assert should_continue is True


def test_collect_category_streams_results_incrementally(monkeypatch) -> None:
    collector = NoonCollector()
    calls = []

    async def fake_open(category_slug: str):
        return object(), object(), object(), ["electronics"]

    async def fake_close(playwright, browser, page) -> None:
        return None

    async def fake_collect_page(browser, page, category_slug: str, subcategory: str, page_number: int):
        calls.append(page_number)
        return ([{"source_product_id": f"SKU-{page_number}"}], page, page_number < 2)

    monkeypatch.setattr(collector, "_open_collection_session", fake_open)
    monkeypatch.setattr(collector, "_close_collection_session", fake_close)
    monkeypatch.setattr(collector, "_collect_page", fake_collect_page)

    stream = collector.collect_category("electronics", max_pages=2)
    first = next(stream)

    assert first["source_product_id"] == "SKU-1"
    assert calls == [1]

    remaining = list(stream)

    assert [item["source_product_id"] for item in remaining] == ["SKU-2"]
    assert calls == [1, 2]


def test_collect_category_uses_adaptive_20_page_cap_after_three_clean_cycles(monkeypatch) -> None:
    collector = NoonCollector()
    collector.__class__._clean_cycle_count = 3
    calls = []

    async def fake_open(category_slug: str):
        return object(), object(), object(), ["electronics"]

    async def fake_close(playwright, browser, page) -> None:
        return None

    async def fake_collect_page(browser, page, category_slug: str, subcategory: str, page_number: int):
        calls.append(page_number)
        return ([{"source_product_id": f"SKU-{page_number}"}], page, page_number < 20)

    monkeypatch.setattr(collector, "_open_collection_session", fake_open)
    monkeypatch.setattr(collector, "_close_collection_session", fake_close)
    monkeypatch.setattr(collector, "_collect_page", fake_collect_page)

    list(collector.collect_category("electronics"))

    assert calls == list(range(1, 21))


def test_collect_category_resets_clean_cycle_count_after_block(monkeypatch) -> None:
    collector = NoonCollector()
    collector.__class__._clean_cycle_count = 3

    async def fake_open(category_slug: str):
        raise BlockDetectedError("blocked")

    monkeypatch.setattr(collector, "_open_collection_session", fake_open)

    with pytest.raises(BlockDetectedError):
        next(collector.collect_category("electronics"))

    assert collector.__class__._clean_cycle_count == 0


@pytest.mark.asyncio
async def test_collect_page_invokes_human_telemetry(monkeypatch) -> None:
    collector = NoonCollector()
    browser = _FakeBrowser()
    context = await browser.new_context()
    page = await context.new_page()
    telemetry_calls = []

    async def _noop() -> None:
        return None

    async def fake_telemetry(page_obj) -> None:
        telemetry_calls.append(page_obj)

    monkeypatch.setattr(collector, "_apply_human_telemetry", fake_telemetry)
    monkeypatch.setattr(collector.parser, "parse_listing_page", lambda html: [{"sku": "SKU1", "name": "Arabic", "price": 10.0, "url": "/p/sku1"}])
    monkeypatch.setattr(
        collector.parser,
        "parse_product",
        lambda raw: {"source_product_id": raw["sku"], "title_ar": raw["name"], "price_original_sar": raw["price"], "price_current_sar": raw["price"], "source_url": raw["url"]},
    )
    monkeypatch.setattr(collector.delay_manager, "sleep_between_pages", _noop)
    monkeypatch.setattr(collector.micro_break, "maybe_take_micro_break", _noop)
    monkeypatch.setattr(collector.micro_break, "should_recycle_context", lambda: False)

    results, _, _ = await collector._collect_page(browser, page, "electronics", "electronics", 1)

    assert len(results) == 1
    assert telemetry_calls == [page]


@pytest.mark.asyncio
async def test_collect_page_raises_block_on_http_403(monkeypatch) -> None:
    collector = NoonCollector()
    browser = _FakeBrowser()
    context = await browser.new_context()
    page = await context.new_page()
    page.response_status = 403

    async def _noop(*args, **kwargs) -> None:
        return None

    monkeypatch.setattr(collector, "_apply_human_telemetry", _noop)

    with pytest.raises(BlockDetectedError, match="HTTP 403"):
        await collector._collect_page(browser, page, "electronics", "electronics", 1)