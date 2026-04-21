from __future__ import annotations

import pytest

from apps.core.exceptions import CollectionError
from apps.scraper.plugins.noon.category_map import NOON_CATEGORY_MAP, resolve_noon_category


def test_all_noon_slugs_map_to_valid_arabic_categories() -> None:
    assert len(NOON_CATEGORY_MAP) == 14
    for slug, category in NOON_CATEGORY_MAP.items():
        assert resolve_noon_category(slug) == category


def test_unknown_noon_slug_raises() -> None:
    with pytest.raises(CollectionError):
        resolve_noon_category("unknown")