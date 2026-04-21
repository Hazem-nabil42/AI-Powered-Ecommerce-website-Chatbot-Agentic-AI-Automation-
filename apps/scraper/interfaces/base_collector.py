from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generator


class BaseCollector(ABC):
    @abstractmethod
    def collect_category(self, category_slug: str, max_pages: int = 50) -> Generator[dict, None, None]:
        """Collect raw product dictionaries from listing pages."""
