from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


class _OutputStream:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._handle = path.open("w", encoding="utf-8")
        self._first = True
        self._handle.write("[")

    def write_payload(self, payload: dict[str, Any]) -> None:
        if not self._first:
            self._handle.write(",\n")
        json.dump(payload, self._handle, ensure_ascii=False)
        self._first = False

    def close(self) -> Path:
        self._handle.write("]")
        self._handle.close()
        return self.path


class OutputFileWriter:
    def __init__(self, output_dir: str | Path) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _path_for(self, category_slug: str) -> Path:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        return self.output_dir / f"products_{category_slug}_{timestamp}.json"

    def open_stream(self, category_slug: str) -> _OutputStream:
        return _OutputStream(self._path_for(category_slug))

    def write(self, category_slug: str, payloads: Iterable[dict[str, Any]]) -> Path:
        stream = self.open_stream(category_slug)
        for payload in payloads:
            stream.write_payload(payload)
        return stream.close()
