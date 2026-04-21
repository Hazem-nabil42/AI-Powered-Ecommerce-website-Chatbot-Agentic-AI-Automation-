import pytest

from apps.core.exceptions import ScraperError
from apps.scraper.interfaces.base_collector import BaseCollector
from apps.scraper.interfaces.base_parser import BaseParser
from apps.scraper.orchestration.registry import PluginRegistry


class DummyCollector(BaseCollector):
    def collect_category(self, category_slug: str, max_pages: int = 5):
        yield {"source_product_id": "x"}


class DummyParser(BaseParser):
    def parse_listing_page(self, html: str) -> list[dict]:
        return []

    def parse_product(self, raw_dict: dict) -> dict:
        return raw_dict


def test_registry_register_and_resolve() -> None:
    registry = PluginRegistry()
    registry.register("amazon", DummyCollector, DummyParser)
    entry = registry.resolve("amazon")
    assert entry.collector_cls is DummyCollector
    assert entry.parser_cls is DummyParser


def test_registry_unknown_platform_raises() -> None:
    registry = PluginRegistry()
    with pytest.raises(ScraperError):
        registry.resolve("unknown")
