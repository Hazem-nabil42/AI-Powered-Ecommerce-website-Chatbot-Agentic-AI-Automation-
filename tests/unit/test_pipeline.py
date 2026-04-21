from pathlib import Path

from apps.scraper.orchestration.normalizer import ProductNormalizer
from apps.scraper.orchestration.output_writer import OutputFileWriter
from apps.scraper.orchestration.pipeline import PipelineOrchestrator
from apps.scraper.orchestration.review_writer import ReviewFileWriter
from apps.scraper.orchestration.validator import PayloadValidator


def test_pipeline_counts_are_correct(tmp_path) -> None:
    validator = PayloadValidator(Path("apps/scraper/schemas/scraper-product.schema.json"))
    orchestrator = PipelineOrchestrator(
        normalizer=ProductNormalizer(),
        validator=validator,
        output_writer=OutputFileWriter(tmp_path),
        review_writer=ReviewFileWriter(tmp_path),
    )
    raw = [
        {
            "asin": "B012345678",
            "title": "منتج",
            "price_current": "120.00",
            "price_original": "150.00",
            "image": "https://example.com/image.jpg",
            "source_url": "https://amazon.sa/dp/B012345678",
            "category_label": "إلكترونيات",
        },
        {
            "asin": "B012345679",
            "title": "منتج",
            "price_current": "120.00",
            "image": "https://example.com/image.jpg",
            "source_url": "https://amazon.sa/dp/B012345679",
            "category_label": "قسم غير معروف",
        },
    ]

    summary = orchestrator.run("electronics", raw)
    assert summary.products_collected == 2
    assert summary.products_valid == 1
    assert summary.products_review == 1
    assert summary.products_rejected == 0
