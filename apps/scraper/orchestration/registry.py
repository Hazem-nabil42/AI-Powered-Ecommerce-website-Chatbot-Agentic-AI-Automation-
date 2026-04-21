from __future__ import annotations

from dataclasses import dataclass

from apps.core.exceptions import ScraperError
from apps.scraper.interfaces.base_collector import BaseCollector
from apps.scraper.interfaces.base_parser import BaseParser


@dataclass(frozen=True)
class PluginEntry:
    collector_cls: type[BaseCollector]
    parser_cls: type[BaseParser]


class PluginRegistry:
    def __init__(self) -> None:
        self._plugins: dict[str, PluginEntry] = {}

    def register(
        self,
        platform: str,
        collector_cls: type[BaseCollector],
        parser_cls: type[BaseParser],
    ) -> None:
        if platform in self._plugins:
            raise ScraperError(f"Plugin already registered for platform: {platform}")
        self._plugins[platform] = PluginEntry(collector_cls=collector_cls, parser_cls=parser_cls)

    def resolve(self, platform: str) -> PluginEntry:
        try:
            return self._plugins[platform]
        except KeyError as exc:
            raise ScraperError(f"Unknown platform: {platform}") from exc


default_registry = PluginRegistry()


def register_builtin_plugins() -> None:
    from apps.scraper.plugins.amazon import register_plugin as register_amazon_plugin
    from apps.scraper.plugins.noon import register_plugin as register_noon_plugin

    register_amazon_plugin()
    register_noon_plugin()
