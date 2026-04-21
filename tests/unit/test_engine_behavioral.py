from __future__ import annotations

from apps.scraper.engine import behavioral


def test_page_delay_uses_gaussian_parameters(monkeypatch) -> None:
    calls: list[tuple[float, float]] = []

    def fake_normal(mean: float, sigma: float) -> float:
        calls.append((mean, sigma))
        return 1.0

    monkeypatch.setattr(behavioral.np.random, "normal", fake_normal)

    assert behavioral.get_page_delay() == 2.5
    assert calls == [(5.0, 2.0)]


def test_category_delay_uses_gaussian_parameters(monkeypatch) -> None:
    monkeypatch.setattr(behavioral.np.random, "normal", lambda mean, sigma: 30.0)
    assert behavioral.get_category_delay() == 30.0


def test_cycle_delay_uses_gaussian_parameters(monkeypatch) -> None:
    monkeypatch.setattr(behavioral.np.random, "normal", lambda mean, sigma: 1000.0)
    assert behavioral.get_cycle_delay() == 1200.0