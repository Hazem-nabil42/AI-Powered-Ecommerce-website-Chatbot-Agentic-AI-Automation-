from apps.scraper.stealth.pacing import DelayManager


def test_delay_in_range() -> None:
    manager = DelayManager(sleep_fn=lambda x: None)
    value = manager.wait()
    assert 8 <= value <= 25


def test_delay_jitter_variance() -> None:
    manager = DelayManager(sleep_fn=lambda x: None)
    samples = [manager.wait() for _ in range(100)]
    assert max(samples) - min(samples) > 3


def test_sequential_enforcement_records_last_delay() -> None:
    manager = DelayManager(sleep_fn=lambda x: None)
    manager.wait()
    second = manager.wait()
    assert manager.last_delay == second
