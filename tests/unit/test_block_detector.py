"""Unit tests for BlockDetector — pattern matching and telemetry."""
from __future__ import annotations

import pytest

from apps.core.exceptions import BlockDetectedError
from apps.scraper.stealth.block_detector import BlockDetector


@pytest.fixture
def detector():
    """BlockDetector with no-op sleep."""
    return BlockDetector(sleep_fn=lambda _: None)


class TestBlockDetector:
    def test_503_raises(self, detector):
        with pytest.raises(BlockDetectedError) as exc_info:
            detector.ensure_not_blocked(503, "server error", "https://amazon.sa/dp/B1")
        assert exc_info.value.telemetry["status_code"] == 503
        assert exc_info.value.telemetry["url"] == "https://amazon.sa/dp/B1"
        assert "backoff_s" in exc_info.value.telemetry

    @pytest.mark.parametrize("body", [
        "Please complete the CAPTCHA below",
        "Access Denied - you do not have permission",
        "Robot Check - please verify you are human",
        "We have detected unusual traffic from your network",
    ])
    def test_pattern_raises(self, detector, body):
        with pytest.raises(BlockDetectedError):
            detector.ensure_not_blocked(200, body, "https://amazon.sa/")

    def test_clean_200_passes(self, detector):
        detector.ensure_not_blocked(200, "<html><body>products</body></html>", "https://amazon.sa/")

    def test_clean_body_with_200_passes(self, detector):
        detector.ensure_not_blocked(200, "Normal product page", "https://amazon.sa/dp/B1")

    def test_sleep_fn_called(self):
        calls = []
        det = BlockDetector(sleep_fn=lambda s: calls.append(s))
        with pytest.raises(BlockDetectedError):
            det.ensure_not_blocked(503, "", "https://test.com")
        assert len(calls) == 1
        assert 60 <= calls[0] <= 120
