from __future__ import annotations

from abc import ABC, abstractmethod


class BaseParser(ABC):
    @abstractmethod
    def parse_listing_page(self, html: str) -> list[dict]:
        """Extract raw product dictionaries from a listing page HTML."""

    @abstractmethod
    def parse_product(self, raw_dict: dict) -> dict:
        """Normalize a single raw product dictionary into parser output."""
