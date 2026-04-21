from __future__ import annotations

from apps.scraper.plugins.noon import stealth


def test_noon_delay_manager_page_and_category_delays(monkeypatch) -> None:
    calls = []

    def fake_normal(mean, sigma):
        calls.append((mean, sigma))
        return 1.0

    monkeypatch.setattr(stealth.np.random, "normal", fake_normal)
    manager = stealth.NoonDelayManager()

    assert manager.inter_page_delay() == 4.0
    assert manager.inter_category_delay() == 40.0
    assert manager.inter_cycle_delay() == 1800.0
    assert calls == [(8.0, 3.0), (90.0, 30.0), (3600.0, 900.0)]


def test_micro_break_tracker_recycles_after_threshold() -> None:
    tracker = stealth.MicroBreakTracker(recycle_every=3)
    tracker.record_page()
    tracker.record_page()
    assert tracker.should_recycle_context() is False
    tracker.record_page()
    assert tracker.should_recycle_context() is True
    tracker.reset_after_recycle()
    assert tracker.pages_since_recycle == 0