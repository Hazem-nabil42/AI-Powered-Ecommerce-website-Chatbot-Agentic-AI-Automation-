from apps.scraper.plugins.amazon.selectors import SELECTORS


def test_selector_has_fallbacks() -> None:
    for chain in SELECTORS.values():
        assert len(chain) >= 2


def test_selector_format() -> None:
    for chain in SELECTORS.values():
        for selector in chain:
            assert isinstance(selector, str)
            assert selector.strip()
