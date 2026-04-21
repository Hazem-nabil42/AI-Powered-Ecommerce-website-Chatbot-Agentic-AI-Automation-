from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


class PayloadValidator:
    def __init__(self, schema_path: str | Path) -> None:
        self.schema_path = Path(schema_path)
        with self.schema_path.open("r", encoding="utf-8") as handle:
            self.schema = json.load(handle)
        self.validator = Draft202012Validator(self.schema)

    def validate(self, payload: dict[str, Any]) -> dict[str, Any]:
        if payload.get("_soft_reject"):
            return {
                "status": "soft_reject",
                "errors": [payload["_soft_reject"]],
            }

        errors = sorted(self.validator.iter_errors(payload), key=lambda e: list(e.path))
        if errors:
            return {
                "status": "hard_reject",
                "errors": [
                    {
                        "path": ".".join(str(part) for part in err.path),
                        "message": err.message,
                    }
                    for err in errors
                ],
            }
        return {"status": "valid", "errors": []}
