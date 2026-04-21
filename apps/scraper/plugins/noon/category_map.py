from __future__ import annotations

from apps.core.exceptions import CollectionError


NOON_CATEGORY_MAP = {
    "electronics-and-mobiles": "إلكترونيات",
    "beauty": "جمال وعناية",
    "home-and-kitchen": "أجهزة منزلية",
    "fashion/men": "ملابس",
    "fashion/women": "ملابس",
    "fashion/kids": "ملابس",
    "toys-and-games": "منوعات",
    "sports-and-outdoors": "منوعات",
    "office-supplies": "منوعات",
    "automotive": "مستلزمات سيارات",
    "noon-supermarket": "منوعات",
    "grocery-store": "منوعات",
}


def resolve_noon_category(slug: str) -> str:
    try:
        return NOON_CATEGORY_MAP[slug]
    except KeyError as exc:
        raise CollectionError(f"Unknown Noon category slug: {slug}") from exc