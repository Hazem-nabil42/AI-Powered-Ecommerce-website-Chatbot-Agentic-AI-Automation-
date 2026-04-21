from __future__ import annotations

import logging
import sys
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

from .config import LOG_DIR


_ROOT_LOGGER_NAME = "scraper"
_LOG_FILE = Path(LOG_DIR) / "scraper.log"
_LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s - %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
_BACKUP_COUNT = 30
_initialized = False


def setup_logging() -> None:
    global _initialized
    if _initialized:
        return
    _initialized = True

    Path(LOG_DIR).mkdir(parents=True, exist_ok=True)

    scraper_logger = logging.getLogger(_ROOT_LOGGER_NAME)
    scraper_logger.setLevel(logging.DEBUG)
    formatter = logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT)

    file_handler = TimedRotatingFileHandler(
        filename=_LOG_FILE,
        when="midnight",
        interval=1,
        backupCount=_BACKUP_COUNT,
        encoding="utf-8",
        utc=True,
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    file_handler.suffix = "%Y-%m-%d"
    scraper_logger.addHandler(file_handler)

    original_excepthook = sys.excepthook

    def logging_excepthook(exc_type, exc_value, exc_tb):
        if issubclass(exc_type, KeyboardInterrupt):
            original_excepthook(exc_type, exc_value, exc_tb)
            return
        logging.getLogger(_ROOT_LOGGER_NAME).critical("Unhandled exception", exc_info=(exc_type, exc_value, exc_tb))

    sys.excepthook = logging_excepthook


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"{_ROOT_LOGGER_NAME}.{name}")