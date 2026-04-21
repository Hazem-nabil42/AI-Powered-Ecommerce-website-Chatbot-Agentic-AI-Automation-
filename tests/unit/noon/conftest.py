from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _reset_noon_collector_state():
    from apps.scraper.plugins.noon.collector import NoonCollector

    NoonCollector.reset_clean_cycle_count()
    yield
    NoonCollector.reset_clean_cycle_count()