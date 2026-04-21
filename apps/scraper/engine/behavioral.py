from __future__ import annotations

import numpy as np


def gaussian_delay(mean: float, sigma: float, minimum: float) -> float:
    delay = float(np.random.normal(mean, sigma))
    return max(delay, minimum)


def get_page_delay() -> float:
    return gaussian_delay(mean=5.0, sigma=2.0, minimum=2.5)


def get_category_delay() -> float:
    return gaussian_delay(mean=60.0, sigma=20.0, minimum=25.0)


def get_cycle_delay() -> float:
    return gaussian_delay(mean=2700.0, sigma=600.0, minimum=1200.0)