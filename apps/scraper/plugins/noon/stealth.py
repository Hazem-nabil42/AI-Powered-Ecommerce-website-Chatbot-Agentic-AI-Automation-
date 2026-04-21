from __future__ import annotations

import asyncio
import random

import numpy as np


class NoonDelayManager:
    def gaussian_delay(self, mean: float, sigma: float, minimum: float) -> float:
        return max(float(np.random.normal(mean, sigma)), minimum)

    def inter_page_delay(self) -> float:
        return self.gaussian_delay(mean=8.0, sigma=5.0, minimum=4.0)

    def inter_category_delay(self) -> float:
        return self.gaussian_delay(mean=90.0, sigma=45.0, minimum=40.0)

    def inter_cycle_delay(self) -> float:
        return self.gaussian_delay(mean=3600.0, sigma=900.0, minimum=1800.0)

    async def sleep_between_pages(self) -> float:
        delay = self.inter_page_delay()
        await asyncio.sleep(delay)
        return delay

    async def sleep_between_categories(self) -> float:
        delay = self.inter_category_delay()
        await asyncio.sleep(delay)
        return delay

    async def sleep_between_cycles(self) -> float:
        delay = self.inter_cycle_delay()
        await asyncio.sleep(delay)
        return delay


class MicroBreakTracker:
    def __init__(self, recycle_every: int = 120) -> None:
        self.recycle_every = recycle_every
        self.pages_since_recycle = 0
        self._next_break = self._pick_interval()
        self._since_break = 0

    @staticmethod
    def _pick_interval() -> int:
        return random.randint(40, 60)

    def record_page(self) -> None:
        self.pages_since_recycle += 1
        self._since_break += 1

    def should_take_micro_break(self) -> bool:
        return self._since_break >= self._next_break

    async def maybe_take_micro_break(self) -> float | None:
        if not self.should_take_micro_break():
            return None
        delay = max(float(np.random.normal(45.0, 15.0)), 20.0)
        await asyncio.sleep(delay)
        self._since_break = 0
        self._next_break = self._pick_interval()
        return delay

    def should_recycle_context(self) -> bool:
        return self.pages_since_recycle >= self.recycle_every

    def reset_after_recycle(self) -> None:
        self.pages_since_recycle = 0