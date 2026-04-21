from __future__ import annotations

import json
import logging
from pathlib import Path

import jsonschema

logger = logging.getLogger(__name__)

_CONTRACTS_DIR = Path(__file__).resolve().parents[3] / "specs" / "003-phase3-notifications" / "contracts"


def _load_schema(filename: str) -> dict:
    schema_path = _CONTRACTS_DIR / filename
    with open(schema_path, encoding="utf-8") as f:
        return json.load(f)


_ALERT_SCHEMA: dict | None = None
_TELEGRAM_SCHEMA: dict | None = None


def _get_alert_schema() -> dict:
    global _ALERT_SCHEMA
    if _ALERT_SCHEMA is None:
        _ALERT_SCHEMA = _load_schema("alert-notification-event.schema.json")
    return _ALERT_SCHEMA


def _get_telegram_schema() -> dict:
    global _TELEGRAM_SCHEMA
    if _TELEGRAM_SCHEMA is None:
        _TELEGRAM_SCHEMA = _load_schema("telegram-deal-post.schema.json")
    return _TELEGRAM_SCHEMA


def validate_alert_event(payload: dict) -> list[str]:
    """Validate an alert notification event against the JSON schema.

    Returns a list of validation error messages (empty if valid).
    """
    errors = []
    try:
        jsonschema.validate(instance=payload, schema=_get_alert_schema())
    except jsonschema.ValidationError as exc:
        errors.append(str(exc.message))
    except jsonschema.SchemaError as exc:
        errors.append(f"Schema error: {exc.message}")
    return errors


def validate_telegram_event(payload: dict) -> list[str]:
    """Validate a telegram deal post event against the JSON schema.

    Returns a list of validation error messages (empty if valid).
    """
    errors = []
    try:
        jsonschema.validate(instance=payload, schema=_get_telegram_schema())
    except jsonschema.ValidationError as exc:
        errors.append(str(exc.message))
    except jsonschema.SchemaError as exc:
        errors.append(f"Schema error: {exc.message}")
    return errors
