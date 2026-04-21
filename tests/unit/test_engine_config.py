from __future__ import annotations

from apps.core.constants import CATEGORY_SLUGS
from apps.scraper.engine.config import CATEGORY_SLUG_MAP, CATEGORIES, CONSECUTIVE_503_SKIP, PAGES_PER_CATEGORY


def test_category_slug_mapping_covers_all_categories() -> None:
    assert len(CATEGORIES) == 12
    assert len(CATEGORY_SLUG_MAP) == 12

    covered = {category["name_ar"] for category in CATEGORIES}
    assert covered == set(CATEGORY_SLUGS.keys())

    for category in CATEGORIES:
        assert category["django_slug"] == CATEGORY_SLUG_MAP[category["slug"]]
        assert category["django_slug"] == CATEGORY_SLUGS[category["name_ar"]]


def test_engine_constants_match_spec() -> None:
    assert PAGES_PER_CATEGORY == 10
    assert CONSECUTIVE_503_SKIP == 5