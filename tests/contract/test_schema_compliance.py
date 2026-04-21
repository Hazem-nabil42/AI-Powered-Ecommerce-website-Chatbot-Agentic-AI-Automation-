from __future__ import annotations

from django.db import models

from apps.core.models import PriceHistory, Product
from apps.scraper.models import IngestionRun


def test_product_schema_matches_required_contract_fields() -> None:
    field_names = {field.name for field in Product._meta.get_fields()}
    required = {
        "category",
        "platform",
        "source_product_id",
        "source_url",
        "title_ar",
        "currency",
        "price_current",
        "price_original",
        "discount_percentage",
        "deal_status",
        "rating_value",
        "rating_count",
        "image_url",
        "extraction_meta",
    }

    assert required.issubset(field_names)
    unique_constraints = {
        tuple(constraint.fields)
        for constraint in Product._meta.constraints
        if isinstance(constraint, models.UniqueConstraint)
    }
    assert ("platform", "source_product_id") in unique_constraints


def test_price_history_schema_exposes_ingestion_run_contract() -> None:
    field_names = {field.name for field in PriceHistory._meta.get_fields()}
    assert {"product", "ingestion_run", "price_current", "price_original", "discount_percentage", "deal_status", "captured_at"}.issubset(field_names)
    ingestion_run_field = PriceHistory._meta.get_field("ingestion_run")
    assert ingestion_run_field.remote_field.model is IngestionRun


def test_ingestion_run_schema_has_required_tracking_fields() -> None:
    field_names = {field.name for field in IngestionRun._meta.get_fields()}
    assert {"source", "category_slug", "status", "started_at", "finished_at", "stats_json"}.issubset(field_names)