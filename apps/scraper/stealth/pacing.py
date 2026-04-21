from __future__ import annotations

import logging
import random
import time
from typing import Callable

logger = logging.getLogger(__name__)


class DelayManager:
    def __init__(
        self,
        rng: random.Random | None = None,
        sleep_fn: Callable[[float], None] | None = None,
    ) -> None:
        self._rng = rng or random.Random()
        self._sleep_fn = sleep_fn or time.sleep
        self._last_delay: float | None = None

    @property
    def last_delay(self) -> float | None:
        return self._last_delay

    def wait(self) -> float:
        delay = self._rng.uniform(10, 20) + self._rng.gauss(0, 2)
        delay = max(8.0, min(25.0, delay))
        self._sleep_fn(delay)
        self._last_delay = delay
        logger.info("delay_applied", extra={"delay_s": round(delay, 3)})
        return delay
