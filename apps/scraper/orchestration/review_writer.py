from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class ReviewFileWriter:
    def __init__(self, output_dir: str | Path) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def write(self, category_slug: str, items: list[dict[str, Any]]) -> Path | None:
        if not items:
            return None
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        path = self.output_dir / f"review_{category_slug}_{timestamp}.json"
        review_items = [
            {
                "payload": item,
                "reason_code": item.get("_soft_reject", {}).get("reason_code", "review"),
                "reason_detail": item.get("_soft_reject", {}).get("reason_detail", "manual review"),
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            for item in items
        ]
        with path.open("w", encoding="utf-8") as handle:
            json.dump(review_items, handle, ensure_ascii=False, indent=2)
        return path
