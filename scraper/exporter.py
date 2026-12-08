"""Atomic JSON and CSV export helpers."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


def export_json(records: list[dict[str, Any]], output_path: str | Path) -> Path:
    """Write records cleanly to a formatted UTF-8 JSON file."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    return path


def export_csv(records: list[dict[str, Any]], output_path: str | Path) -> Path:
    """Write uniform dictionary records to UTF-8 CSV."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")

    fieldnames: list[str] = []
    for row in records:
        for k in row.keys():
            if k not in fieldnames:
                fieldnames.append(k)

    with tmp.open("w", newline="", encoding="utf-8") as fh:
        if fieldnames:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(records)
    tmp.replace(path)
    return path
