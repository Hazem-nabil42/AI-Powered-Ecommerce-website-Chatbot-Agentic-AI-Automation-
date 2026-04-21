from __future__ import annotations

import pytest

from apps.core.models import Category, PriceHistory, Product
from apps.scraper.engine.pipeline import DjangoORMPipeline
from apps.scraper.models import IngestionRun, IngestionRunItem, ReviewQueue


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


def sample_item(**overrides):
    payload = {
        "asin": "B012345678",
        "title": "منتج تجريبي",
        "product_url": "https://www.amazon.sa/dp/B012345678",
        "image_url": "https://example.com/image.jpg",
        "current_price": "199.99",
        "currency": "SAR",
        "list_price": "249.99",
        "rating": "4.6",
        "review_count": "1234",
        "badge_label": "Best Seller",
        "badge_text": "Deal",
        "stock_status": "In stock",
        "coupon_text": "وفر 10 ريال",
        "is_sponsored": False,
        "delivery_info": "غدًا",
        "category": "electronics",
        "category_slug": "electronics",
        "category_name_ar": "إلكترونيات",
        "page_number": 1,
        "scraped_at": "2026-03-22T12:00:00+00:00",
    }
    payload.update(overrides)
    return payload


@pytest.mark.django_db
@pytest.mark.asyncio
async def test_pipeline_creates_product_and_price_history() -> None:
    Category.objects.create(name_ar="إلكترونيات", slug="electronics")
    pipeline = DjangoORMPipeline()
    spider = _Spider()

    await pipeline.open_spider(spider)
    await pipeline.process_item(sample_item(), spider)
    await pipeline.close_spider(spider)

    product = Product.objects.get(platform="amazon", source_product_id="B012345678")
    history = PriceHistory.objects.get(product=product)
    run = IngestionRun.objects.get(pk=pipeline.run.pk)

    assert product.category.slug == "electronics"
    assert product.price_current == 19999
    assert product.price_original == 24999
    assert product.discount_percentage == 20
    assert product.deal_status == Product.DEAL_ACTIVE
    assert history.ingestion_run_id == run.id
    assert IngestionRunItem.objects.get(run=run).outcome == IngestionRunItem.OUTCOME_CREATED
    assert run.status == IngestionRun.STATUS_SUCCESS


@pytest.mark.django_db
@pytest.mark.asyncio
async def test_pipeline_skips_history_when_price_is_unchanged() -> None:
    Category.objects.create(name_ar="إلكترونيات", slug="electronics")
    pipeline = DjangoORMPipeline()
    spider = _Spider()

    await pipeline.open_spider(spider)
    await pipeline.process_item(sample_item(), spider)
    await pipeline.process_item(sample_item(title="منتج محدث بدون تغيير سعر"), spider)

    product = Product.objects.get(platform="amazon", source_product_id="B012345678")
    outcomes = list(IngestionRunItem.objects.filter(run=pipeline.run).values_list("outcome", flat=True))

    assert PriceHistory.objects.filter(product=product).count() == 1
    assert outcomes == [IngestionRunItem.OUTCOME_CREATED, IngestionRunItem.OUTCOME_SKIPPED]
    assert pipeline.stats.created == 1
    assert pipeline.stats.skipped == 1


@pytest.mark.django_db
@pytest.mark.asyncio
async def test_pipeline_updates_history_when_price_changes() -> None:
    Category.objects.create(name_ar="جوالات", slug="jawwalat")
    pipeline = DjangoORMPipeline()
    spider = _Spider()

    await pipeline.open_spider(spider)
    await pipeline.process_item(sample_item(category="mobiles", category_slug="mobiles", category_name_ar="جوالات"), spider)
    await pipeline.process_item(
        sample_item(
            category="mobiles",
            category_slug="mobiles",
            category_name_ar="جوالات",
            current_price="149.99",
            list_price="249.99",
        ),
        spider,
    )

    product = Product.objects.get(platform="amazon", source_product_id="B012345678")
    outcomes = list(IngestionRunItem.objects.filter(run=pipeline.run).values_list("outcome", flat=True))

    assert product.category.slug == "jawwalat"
    assert PriceHistory.objects.filter(product=product).count() == 2
    assert outcomes == [IngestionRunItem.OUTCOME_CREATED, IngestionRunItem.OUTCOME_UPDATED]
    assert pipeline.stats.updated == 1


@pytest.mark.django_db
@pytest.mark.asyncio
async def test_pipeline_routes_missing_asin_to_review_queue() -> None:
    Category.objects.create(name_ar="إلكترونيات", slug="electronics")
    pipeline = DjangoORMPipeline()
    spider = _Spider()

    await pipeline.open_spider(spider)
    await pipeline.process_item(sample_item(asin=""), spider)

    review = ReviewQueue.objects.get(run=pipeline.run)
    run_item = IngestionRunItem.objects.get(run=pipeline.run)

    assert review.reason_code == "MISSING_ASIN"
    assert run_item.outcome == IngestionRunItem.OUTCOME_SKIPPED
    assert pipeline.stats.failed == 1


@pytest.mark.django_db
@pytest.mark.asyncio
async def test_pipeline_routes_missing_price_to_review_queue() -> None:
    Category.objects.create(name_ar="إلكترونيات", slug="electronics")
    pipeline = DjangoORMPipeline()
    spider = _Spider()

    await pipeline.open_spider(spider)
    await pipeline.process_item(sample_item(current_price=None), spider)

    review = ReviewQueue.objects.get(run=pipeline.run)
    run_item = IngestionRunItem.objects.get(run=pipeline.run)

    assert review.reason_code == "VALIDATION_ERROR"
    assert run_item.outcome == IngestionRunItem.OUTCOME_FAILED
    assert pipeline.stats.failed == 1