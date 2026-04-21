from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.core.constants import ARABIC_CATEGORIES, CATEGORY_SLUGS
from apps.core.models import Category


class Command(BaseCommand):
    help = "Seed the 12 static Arabic categories"

    def handle(self, *args, **options):
        created = 0
        for name_ar in ARABIC_CATEGORIES:
            slug = CATEGORY_SLUGS[name_ar]
            _, was_created = Category.objects.get_or_create(
                name_ar=name_ar,
                defaults={"slug": slug, "is_active": True},
            )
            if was_created:
                created += 1
        self.stdout.write(f"Seed complete. Created={created}, total={Category.objects.count()}")
