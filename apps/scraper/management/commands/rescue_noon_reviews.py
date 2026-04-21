from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.core.constants import HALALA_FACTOR
from apps.scraper.models import ReviewQueue
from apps.scraper.orchestration.normalizer import ProductNormalizer
from apps.scraper.orchestration.publisher import DBPublisher
from apps.scraper.orchestration.taxonomy_mapper import TaxonomyMapper


class Command(BaseCommand):
    help = (
        "Re-normalise Noon ReviewQueue items that failed with unknown_category, "
        "publish any that are now mappable, and mark them STATUS_APPROVED. "
        "Uses the existing payload_json — no re-scraping."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            default=False,
            help="Print what would happen without writing to the DB.",
        )

    def handle(self, *args, **options):
        dry_run: bool = options["dry_run"]
        mapper = TaxonomyMapper()
        publisher = DBPublisher()

        qs = ReviewQueue.objects.filter(
            platform="noon",
            reason_code="SOFT_REJECT",
            status=ReviewQueue.STATUS_PENDING,
        )
        total = qs.count()
        self.stdout.write(f"[rescue_noon_reviews] Found {total} pending SOFT_REJECT items for Noon.")

        scanned = 0
        rescued = 0
        still_unmapped: dict[str, int] = {}
        errors = 0

        for item in qs.iterator():
            scanned += 1
            payload = dict(item.payload_json)

            # Only handle unknown_category items
            soft_reject = payload.get("_soft_reject", {})
            if soft_reject.get("reason_code") != "unknown_category":
                continue

            source_label = payload.get("source_category_label") or ""
            mapped = mapper.map_category(source_label)
            if not mapped:
                still_unmapped[source_label] = still_unmapped.get(source_label, 0) + 1
                continue

            mapped_category, _ = mapped

            # Build a publishable payload by removing soft-reject and patching category.
            # If the payload contains _raw_noon_fields (lossless rescue path added after
            # the initial deployment), reconstruct a full normalised product with real
            # prices.  Otherwise fall back to the stub path (price_current=0).
            base_payload = {k: v for k, v in payload.items() if k not in ("_soft_reject", "_raw_noon_fields")}
            base_payload["mapped_static_category"] = mapped_category

            raw_fields = payload.get("_raw_noon_fields")
            if raw_fields:
                def _to_halala(v):
                    if v in (None, ""):
                        return None
                    try:
                        return int(round(float(v) * HALALA_FACTOR))
                    except (TypeError, ValueError):
                        return None

                price_current = _to_halala(raw_fields.get("price_current_sar"))
                price_original = _to_halala(raw_fields.get("price_original_sar"))
                if price_current is not None:
                    base_payload["price_current"] = price_current
                    base_payload["price_original"] = price_original
                    if price_original and price_original > price_current:
                        discount = int(round(((price_original - price_current) / price_original) * 100))
                        base_payload["discount_percentage"] = max(1, min(100, discount))
                    else:
                        base_payload["discount_percentage"] = 0
                        base_payload["price_original"] = None
                image_urls = raw_fields.get("image_urls") or []
                if image_urls:
                    base_payload["image_url"] = image_urls[0]
                    base_payload["gallery_urls"] = [
                        {"url": u, "alt_text": None, "sort_order": i} for i, u in enumerate(image_urls)
                    ]
                base_payload["brand"] = raw_fields.get("brand") or base_payload.get("brand")
                base_payload["rating_value"] = raw_fields.get("rating_value")
                base_payload["rating_count"] = raw_fields.get("rating_count")
                title_ar = raw_fields.get("title_ar") or raw_fields.get("title_en")
                if title_ar:
                    base_payload["title_ar"] = title_ar
                base_payload["title_en"] = raw_fields.get("title_en")

            rescue_payload = base_payload

            if dry_run:
                self.stdout.write(
                    f"  [DRY-RUN] Would rescue id={item.pk} "
                    f"slug={source_label!r} → {mapped_category!r} "
                    f"product={payload.get('source_product_id')!r}"
                )
                rescued += 1
                continue

            try:
                summary = publisher.upsert_products([rescue_payload])
                if summary.failed:
                    raise RuntimeError(f"publisher returned failed=1 for id={item.pk}")
                item.status = ReviewQueue.STATUS_APPROVED
                item.reason_detail = f"Rescued by rescue_noon_reviews: {source_label!r} → {mapped_category!r}"
                item.save(update_fields=["status", "reason_detail"])
                rescued += 1
            except Exception as exc:
                errors += 1
                self.stderr.write(
                    f"  [ERROR] id={item.pk} product={payload.get('source_product_id')!r}: {exc}"
                )

        # Report
        prefix = "[DRY-RUN] " if dry_run else ""
        self.stdout.write(self.style.SUCCESS(
            f"\n{prefix}rescue_noon_reviews complete\n"
            f"  Scanned : {scanned}\n"
            f"  Rescued : {rescued}\n"
            f"  Errors  : {errors}\n"
            f"  Still unmapped: {sum(still_unmapped.values())} "
            f"({dict(still_unmapped)})"
        ))

        if still_unmapped:
            self.stdout.write(
                self.style.WARNING(
                    "  → Add the above slugs to TaxonomyMapper to rescue remaining items."
                )
            )

        if dry_run:
            self.stdout.write("  → Re-run without --dry-run to apply changes.")
