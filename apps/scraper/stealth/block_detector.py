from __future__ import annotations

import random
import time
from typing import Callable

from apps.core.exceptions import BlockDetectedError


class BlockDetector:
    PATTERNS = ("captcha", "access denied", "robot check", "unusual traffic")

    def __init__(self, sleep_fn: Callable[[float], None] | None = None) -> None:
        self._sleep_fn = sleep_fn or time.sleep

    def ensure_not_blocked(self, status_code: int, body_text: str, url: str) -> None:
        lowered = body_text.lower()
        blocked = status_code == 503 or any(pattern in lowered for pattern in self.PATTERNS)
        if not blocked:
            return
        backoff = random.uniform(60, 120)
        telemetry = {"status_code": status_code, "url": url, "backoff_s": round(backoff, 2)}
        self._sleep_fn(backoff)
        raise BlockDetectedError("Block detected while scraping", telemetry=telemetry)
