from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable

from apps.scraper.orchestration.normalizer import ProductNormalizer
from apps.scraper.orchestration.output_writer import OutputFileWriter
from apps.scraper.orchestration.publisher import DBPublisher
from apps.scraper.orchestration.review_writer import ReviewFileWriter
from apps.scraper.orchestration.validator import PayloadValidator
from apps.scraper.models import IngestionRun, ReviewQueue


@dataclass
class ScrapeRunSummary:
    category: str
    products_collected: int = 0
    products_valid: int = 0
    products_review: int = 0
    products_rejected: int = 0
    errors: list[dict[str, Any]] = field(default_factory=list)
    output_file: str | None = None
    review_file: str | None = None


class PipelineOrchestrator:
    def __init__(
        self,
        normalizer: ProductNormalizer,
        validator: PayloadValidator,
        output_writer: OutputFileWriter,
        review_writer: ReviewFileWriter,
    ) -> None:
        self.normalizer = normalizer
        self.validator = validator
        self.output_writer = output_writer
        self.review_writer = review_writer

    def run(self, category_slug: str, raw_products: Iterable[dict[str, Any]]) -> ScrapeRunSummary:
        summary = ScrapeRunSummary(category=category_slug)
        review_payloads: list[dict[str, Any]] = []
        output_stream = self.output_writer.open_stream(category_slug)

        for raw in raw_products:
            summary.products_collected += 1
            try:
                normalized = self.normalizer.normalize(raw)
                result = self.validator.validate(normalized)
                status = result["status"]
                if status == "valid":
                    output_stream.write_payload(normalized)
                    summary.products_valid += 1
                elif status == "soft_reject":
                    review_payloads.append(normalized)
                    summary.products_review += 1
                else:
                    summary.products_rejected += 1
                    summary.errors.extend(result["errors"])
            except Exception as exc:
                summary.products_rejected += 1
                summary.errors.append({"message": str(exc), "type": type(exc).__name__})

        output_file = output_stream.close()
        review_file = self.review_writer.write(category_slug, review_payloads)
        summary.output_file = str(output_file)
        summary.review_file = str(review_file) if review_file else None
        return summary


class OrchestrationPipeline:
    def __init__(
        self,
        normalizer: ProductNormalizer,
        validator: PayloadValidator,
        publisher: DBPublisher,
    ) -> None:
        self.normalizer = normalizer
        self.validator = validator
        self.publisher = publisher

    def run(self, raw_products: Iterable[dict[str, Any]], run: IngestionRun | None = None) -> dict[str, int]:
        valid_payloads: list[dict[str, Any]] = []
        failed = 0
        reviewed = 0

        for raw in raw_products:
            try:
                normalized = self.normalizer.normalize(raw)
                result = self.validator.validate(normalized)
                status = result["status"]
                if status == "valid":
                    valid_payloads.append(normalized)
                elif status == "soft_reject":
                    reviewed += 1
                    self._push_review_item(
                        run=run,
                        payload=normalized,
                        reason_code="SOFT_REJECT",
                        reason_detail=self._format_errors(result.get("errors", [])),
                    )
                else:
                    failed += 1
                    self._push_review_item(
                        run=run,
                        payload=normalized,
                        reason_code="VALIDATION_FAILED",
                        reason_detail=self._format_errors(result.get("errors", [])),
                    )
            except Exception as exc:
                failed += 1
                self._push_review_item(
                    run=run,
                    payload=raw,
                    reason_code="PIPELINE_EXCEPTION",
                    reason_detail=str(exc),
                )

        summary = self.publisher.upsert_products(valid_payloads, run=run)
        return {
            "processed": summary.processed + reviewed + failed,
            "created": summary.created,
            "updated": summary.updated,
            "failed": summary.failed + failed,
            "reviewed": reviewed,
        }

    @staticmethod
    def _format_errors(errors: list[dict[str, Any]]) -> str:
        if not errors:
            return ""
        chunks: list[str] = []
        for err in errors:
            path = err.get("path")
            message = err.get("message") or err.get("reason_detail") or str(err)
            if path:
                chunks.append(f"{path}: {message}")
            else:
                chunks.append(str(message))
        return " | ".join(chunks)

    @staticmethod
    def _push_review_item(
        *,
        run: IngestionRun | None,
        payload: dict[str, Any],
        reason_code: str,
        reason_detail: str,
    ) -> None:
        if not run:
            return
        ReviewQueue.objects.create(
            run=run,
            platform=payload.get("platform", "amazon"),
            source_product_id=payload.get("source_product_id"),
            reason_code=reason_code,
            reason_detail=reason_detail,
            payload_json=payload,
        )
