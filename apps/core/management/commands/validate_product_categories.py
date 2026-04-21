"""
Management command to validate that products are correctly categorized.
Ensures no mismatches like furniture labeled as clothes.
"""

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q
from apps.core.models import Product, Category
from apps.scraper.models import ReviewQueue


# Define keyword mappings for each category to validate categorization
CATEGORY_KEYWORDS = {
    "إلكترونيات": [
        "phone", "mobile", "laptop", "computer", "tablet", "camera", "headphone",
        "speaker", "charger", "processor", "monitor", "keyboard", "mouse",
        "هاتف", "جوال", "لابتوب", "حاسوب", "كمبيوتر", "جهاز"
    ],
    "الملابس والأحذية": [
        "shirt", "dress", "pants", "shoes", "jacket", "sweater", "hoodie",
        "قميص", "فستان", "بنطال", "حذاء", "معطف", "كنزة", "ملابس"
    ],
    "العناية الشخصية": [
        "shampoo", "soap", "cream", "lotion", "perfume", "deodorant", "toothpaste",
        "شامبو", "صابون", "كريم", "عطر", "معجون"
    ],
    "الأثاث": [
        "chair", "table", "sofa", "bed", "desk", "cabinet", "shelf", "couch",
        "كرسي", "طاولة", "أريكة", "سرير", "خزانة", "رف", "أثاث"
    ],
    "الكتب": [
        "book", "novel", "story", "publication", "guide", "manual",
        "كتاب", "رواية", "قصة", "دليل"
    ],
    "الألعاب": [
        "game", "toy", "puzzle", "action", "board game", "video game",
        "لعبة", "لعب", "ألغاز"
    ],
    "المنتجات الغذائية": [
        "food", "snack", "candy", "chocolate", "coffee", "tea", "spice",
        "milk", "cheese", "butter", "oil", "juice", "water",
        "طعام", "وجبة", "حلوى", "شوكولاتة", "قهوة", "شاي", "لبن", "جبن"
    ],
    "مستلزمات المنزل": [
        "furniture", "decoration", "carpet", "curtain", "lamp", "pillow", "bed",
        "ديكور", "سجاد", "ستار", "مصباح", "وسادة", "سادات"
    ],
    "الرياضة واللياقة": [
        "sport", "fitness", "gym", "weight", "exercise", "yoga", "ball", "racket",
        "رياضة", "لياقة", "عدو", "يوجا", "كرة", "مضرب"
    ],
    "الحيوانات الأليفة": [
        "pet", "dog", "cat", "bird", "fish", "animal", "toy pet",
        "حيوان", "كلب", "قط", "طائر", "سمك"
    ],
    "السيارات": [
        "car", "vehicle", "motorcycle", "bike", "accessories", "tire", "oil",
        "سيارة", "دراجة", "ملحقات"
    ],
    "الجمال والنظافة": [
        "makeup", "cosmetic", "brush", "mirror", "nail", "beauty",
        "مكياج", "تجميل", "فرشاة", "مرآة", "أظافر"
    ],
}


class Command(BaseCommand):
    help = "Validate that products are correctly categorized. Detects potential miscategorizations."

    def add_arguments(self, parser):
        parser.add_argument(
            "--fix",
            action="store_true",
            help="Automatically fix detected miscategorizations (moves to ReviewQueue for manual review)",
        )
        parser.add_argument(
            "--report",
            action="store_true",
            help="Generate a detailed report of miscategorizations",
        )
        parser.add_argument(
            "--category",
            type=str,
            help="Validate only products in a specific category (by name_ar)",
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("🔍 Starting Product Categorization Validation...\n"))

        # Get products to validate
        products = Product.objects.select_related("category").all()

        if options["category"]:
            try:
                category = Category.objects.get(name_ar=options["category"])
                products = products.filter(category=category)
                self.stdout.write(f"Validating category: {category.name_ar}")
            except Category.DoesNotExist:
                raise CommandError(f"Category '{options['category']}' not found")

        issues_found = []
        validated_count = 0
        mismatched_count = 0

        for product in products:
            validation_result = self._validate_product_category(product)

            if validation_result["is_valid"]:
                validated_count += 1
            else:
                mismatched_count += 1
                issues_found.append(validation_result)
                
                if not options["report"]:
                    self.stdout.write(
                        self.style.WARNING(
                            f"❌ MISMATCH: {product.title_ar[:50]}...\n"
                            f"   Category: {product.category.name_ar}\n"
                            f"   Issue: {validation_result['reason']}\n"
                        )
                    )

                if options["fix"]:
                    self._move_to_review_queue(product, validation_result)

        # Summary Report
        total_products = products.count()
        self.stdout.write("\n" + "=" * 80)
        self.stdout.write(self.style.SUCCESS(f"✅ Total Products Checked: {total_products}"))
        self.stdout.write(self.style.SUCCESS(f"✅ Correctly Categorized: {validated_count}"))
        self.stdout.write(self.style.WARNING(f"⚠️  Miscategorized: {mismatched_count}"))
        self.stdout.write(self.style.SUCCESS(f"📊 Accuracy Rate: {(validated_count/total_products*100):.1f}%"))
        self.stdout.write("=" * 80 + "\n")

        if options["report"] and issues_found:
            self._generate_report(issues_found)

        if options["fix"] and mismatched_count > 0:
            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ Moved {mismatched_count} products to ReviewQueue for manual inspection"
                )
            )

    def _validate_product_category(self, product):
        """
        Validate if a product is in the correct category.
        Returns dict with validation result and reason.
        """
        # Combine title and description for keyword matching
        search_text = (
            f"{product.title_ar or ''} {product.title_en or ''} {product.description_ar or ''} {product.brand or ''}"
        ).lower()

        category_name = product.category.name_ar
        keywords = CATEGORY_KEYWORDS.get(category_name, [])

        # Check if any keywords match
        keyword_match = any(keyword.lower() in search_text for keyword in keywords)

        if not keyword_match:
            # Try to find a better matching category
            better_category = self._find_better_category(search_text)
            if better_category and better_category.id != product.category.id:
                return {
                    "is_valid": False,
                    "product": product,
                    "current_category": category_name,
                    "suggested_category": better_category.name_ar,
                    "reason": f"Should likely be in '{better_category.name_ar}' instead",
                }

        return {"is_valid": True, "product": product}

    def _find_better_category(self, search_text):
        """Find the most likely category based on keywords."""
        best_match = None
        best_match_count = 0

        for category_name, keywords in CATEGORY_KEYWORDS.items():
            match_count = sum(1 for keyword in keywords if keyword.lower() in search_text)
            if match_count > best_match_count:
                best_match_count = match_count
                try:
                    best_match = Category.objects.get(name_ar=category_name)
                except Category.DoesNotExist:
                    pass

        return best_match if best_match_count > 0 else None

    def _move_to_review_queue(self, product, validation_result):
        """Move problematic product to ReviewQueue."""
        ReviewQueue.objects.create(
            status=ReviewQueue.STATUS_PENDING,
            reason_code="CATEGORY_MISMATCH",
            payload={
                "product_id": product.id,
                "current_category": validation_result.get("current_category"),
                "suggested_category": validation_result.get("suggested_category"),
                "title": product.title_ar,
                "reason": validation_result["reason"],
            },
        )

    def _generate_report(self, issues):
        """Generate a detailed report of categorization issues."""
        report_lines = [
            "\n" + "=" * 80,
            "📋 CATEGORIZATION VALIDATION REPORT",
            "=" * 80 + "\n",
        ]

        # Group by suggested category
        by_category = {}
        for issue in issues:
            suggested = issue.get("suggested_category", "UNKNOWN")
            if suggested not in by_category:
                by_category[suggested] = []
            by_category[suggested].append(issue)

        for suggested_cat, items in sorted(by_category.items()):
            report_lines.append(f"\n📁 Should be in: {suggested_cat} ({len(items)} products)")
            report_lines.append("-" * 80)
            for item in items[:5]:  # Show first 5
                report_lines.append(
                    f"  • {item['product'].title_ar[:60]}\n"
                    f"    Currently: {item['current_category']} → {item['reason']}"
                )
            if len(items) > 5:
                report_lines.append(f"  ... and {len(items) - 5} more")

        report_lines.extend(["", "=" * 80])
        self.stdout.write("\n".join(report_lines))
