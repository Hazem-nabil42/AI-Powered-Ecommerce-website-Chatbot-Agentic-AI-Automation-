from apps.scraper.orchestration.taxonomy_mapper import TaxonomyMapper


def test_taxonomy_known_label_maps() -> None:
    result = TaxonomyMapper().map_category("إلكترونيات")
    assert result is not None
    assert result[0] == "إلكترونيات"


def test_taxonomy_unknown_label_returns_none() -> None:
    result = TaxonomyMapper().map_category("قسم غير معروف")
    assert result is None


def test_taxonomy_all_categories_covered() -> None:
    assert TaxonomyMapper().has_coverage_for_all_categories()
