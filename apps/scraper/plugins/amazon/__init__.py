from apps.scraper.orchestration.registry import default_registry
from apps.scraper.plugins.amazon.collector import AmazonCollector
from apps.scraper.plugins.amazon.parser import AmazonParser


def register_plugin() -> None:
    try:
        default_registry.register("amazon", AmazonCollector, AmazonParser)
    except Exception:
        # Ignore duplicate registration in repeated imports.
        pass


register_plugin()
