class ScraperError(Exception):
    """Base error for scraper engine."""


class CollectionError(ScraperError):
    pass


class ParseError(ScraperError):
    pass


class NormalizationError(ScraperError):
    pass


class ValidationError(ScraperError):
    pass


class BlockDetectedError(ScraperError):
    def __init__(self, message: str, telemetry: dict | None = None) -> None:
        super().__init__(message)
        self.telemetry = telemetry or {}


class TaxonomyMappingError(ScraperError):
    pass
