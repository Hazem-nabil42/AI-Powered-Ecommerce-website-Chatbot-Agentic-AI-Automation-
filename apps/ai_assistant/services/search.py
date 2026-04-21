from __future__ import annotations

from django.db.models import Q
import re
import logging

from apps.core.models import Product

logger = logging.getLogger(__name__)


def search_products(query_text: str, context: dict | None = None, limit: int = 5):
    """
    Search products by query text, breaking it into keywords.
    Supports Arabic and English searches.
    """
    query_text = query_text.strip()
    if not query_text:
        logger.debug(f"search_products: Empty query")
        return []
    
    # Split query into keywords (min 2 characters)
    keywords = []
    parts = re.split(r'\s+|،|,', query_text)
    
    for part in parts:
        part = part.strip()
        if len(part) >= 2:
            keywords.append(part)
    
    if not keywords:
        keywords = [query_text]
    
    logger.debug(f"search_products: query='{query_text}' keywords={keywords}")
    
    # Build Q object for searching
    q_objects = Q()
    for keyword in keywords:
        q_objects |= (
            Q(title_ar__icontains=keyword)
            | Q(title_en__icontains=keyword)
            | Q(brand__icontains=keyword)
            | Q(description_ar__icontains=keyword)
        )
    
    queryset = (
        Product.objects.select_related("category")
        .filter(
            q_objects,
            category__is_active=True,
        )
        .exclude(deal_status=Product.DEAL_EXPIRED)
        .order_by("-discount_percentage", "price_current")
    )

    if context:
        category_id = context.get("category_id")
        platform = context.get("platform")
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        if platform:
            queryset = queryset.filter(platform=platform)

    results = list(queryset[:limit])
    logger.debug(f"search_products: Found {len(results)} results")
    return results