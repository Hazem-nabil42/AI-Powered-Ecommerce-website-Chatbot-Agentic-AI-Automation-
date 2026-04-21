from __future__ import annotations

import asyncio
import random
from collections.abc import Awaitable


async def _await_maybe(result: object) -> None:
    if isinstance(result, Awaitable):
        await result


async def simulate_human(page: object) -> None:
    for _ in range(random.randint(2, 4)):
        x = random.randint(10, 900)
        y = random.randint(10, 700)
        await _await_maybe(page.mouse.move(x, y))
        await asyncio.sleep(random.uniform(0.5, 1.2))

    viewport = await page.evaluate("() => window.innerHeight || 1000")
    scroll_distance = int(viewport * random.uniform(0.3, 0.7))
    await _await_maybe(page.mouse.wheel(0, scroll_distance))
    await asyncio.sleep(random.uniform(0.5, 2.0))
