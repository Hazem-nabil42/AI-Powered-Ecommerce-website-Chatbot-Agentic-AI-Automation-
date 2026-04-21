from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.scraper.services.deal_lifecycle import deactivate_expired_deals_logic


class Command(BaseCommand):
    help = "Deactivate expired deals in bulk"

    def handle(self, *args, **options):
        updated = deactivate_expired_deals_logic()
        self.stdout.write(f"Deactivated deals: {updated}")
