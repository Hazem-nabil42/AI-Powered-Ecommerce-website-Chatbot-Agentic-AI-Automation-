from __future__ import annotations

from pathlib import Path
from time import perf_counter

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.core.constants import CATEGORY_SEED_URLS
from apps.scraper.orchestration.normalizer import ProductNormalizer
from apps.scraper.orchestration.output_writer import OutputFileWriter
from apps.scraper.orchestration.pipeline import PipelineOrchestrator
from apps.scraper.orchestration.registry import default_registry
from apps.scraper.orchestration.review_writer import ReviewFileWriter
from apps.scraper.orchestration.validator import PayloadValidator
from apps.scraper.plugins.amazon import register_plugin
from apps.scraper.plugins.amazon.fetcher import ScraplingFetcher


class Command(BaseCommand):
    help = "Run Amazon scraper pipeline and save validated JSON output"

    def add_arguments(self, parser) -> None:
        parser.add_argument("--category", type=str)
        parser.add_argument("--all", action="store_true")
        parser.add_argument("--noop-fetcher", action="store_true")
        parser.add_argument("--max-pages", type=int, default=5)

    def handle(self, *args, **options):
        register_plugin()
        category = options.get("category")
        run_all = options.get("all", False)
        use_noop_fetcher = options.get("noop_fetcher", False)
        max_pages = int(options.get("max_pages", 5) or 5)

        if bool(category) == bool(run_all):
            raise CommandError("Use exactly one of --category or --all")

        categories = list(CATEGORY_SEED_URLS.keys()) if run_all else [category]
        for slug in categories:
            if slug not in CATEGORY_SEED_URLS:
                raise CommandError(f"Unknown category slug: {slug}")

        output_dir = Path(getattr(settings, "OUTPUT_DIR", "output"))
        output_dir.mkdir(parents=True, exist_ok=True)
        if not output_dir.exists() or not output_dir.is_dir():
            raise CommandError("Output directory is not writable")

        schema_path = Path("apps/scraper/schemas/scraper-product.schema.json")
        validator = PayloadValidator(schema_path)
        orchestrator = PipelineOrchestrator(
            normalizer=ProductNormalizer(),
            validator=validator,
            output_writer=OutputFileWriter(output_dir),
            review_writer=ReviewFileWriter(output_dir),
        )

        # Collector creation requires runtime fetcher integration. This command
        # keeps wiring complete and can accept mocked collector via plugin tests.
        entry = default_registry.resolve("amazon")
        fetcher = _NoopFetcher() if use_noop_fetcher else ScraplingFetcher()
        collector = entry.collector_cls(fetcher=fetcher)

        started = perf_counter()
        for slug in categories:
            raw_products = collector.collect_category(slug, max_pages=max_pages)
            summary = orchestrator.run(slug, raw_products)
            duration = perf_counter() - started
            self.stdout.write(
                f"category={slug} scraped={summary.products_collected} valid={summary.products_valid} "
                f"review={summary.products_review} rejected={summary.products_rejected} "
                f"errors={len(summary.errors)} output={summary.output_file} review_file={summary.review_file} "
                f"duration_s={duration:.2f}"
            )


class _NoopFetcher:
    def fetch(self, url: str, **kwargs):
        class _Response:
            status = 200
            text = "<div data-asin='B012345678'></div>"

        return _Response()
