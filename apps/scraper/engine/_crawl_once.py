from __future__ import annotations

import os
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Default to dev settings for local development. Production must set
# DJANGO_SETTINGS_MODULE explicitly before this subprocess starts.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

from apps.scraper.engine.logger_setup import setup_logging


django.setup()


def main() -> None:
    setup_logging()

    from apps.scraper.engine import settings as engine_settings
    from apps.scraper.engine.spider import AmazonSaSpider

    scrapy_settings = get_project_settings()
    for key in dir(engine_settings):
        if key.isupper():
            scrapy_settings.set(key, getattr(engine_settings, key))

    process = CrawlerProcess(scrapy_settings)
    process.crawl(AmazonSaSpider)
    process.start()


if __name__ == "__main__":
    main()