from __future__ import annotations

from django.utils import timezone

from apps.core.models import Product


def deactivate_expired_deals_logic() -> int:
    now = timezone.now()
    updated = Product.objects.filter(
        deal_status=Product.DEAL_ACTIVE,
        deal_expires_at__isnull=False,
        deal_expires_at__lte=now,
    ).update(deal_status=Product.DEAL_EXPIRED, discount_percentage=0)
    return int(updated)
