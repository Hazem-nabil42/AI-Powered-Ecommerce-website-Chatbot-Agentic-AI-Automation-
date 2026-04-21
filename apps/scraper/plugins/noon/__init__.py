from __future__ import annotations

from apps.scraper.orchestration.registry import default_registry


def register_plugin() -> None:
    from apps.scraper.plugins.noon.collector import NoonCollector
    from apps.scraper.plugins.noon.parser import NoonParser

    if "noon" not in default_registry._plugins:
        default_registry.register("noon", NoonCollector, NoonParser)
