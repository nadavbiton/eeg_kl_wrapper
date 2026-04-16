from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_manifest(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"version": 1, "runs": []}
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_manifest(path: Path, manifest: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def is_success(manifest: dict[str, Any], run_id: str) -> bool:
    for row in manifest.get("runs", []):
        if str(row.get("run_id", "")) == run_id and str(row.get("status", "")) == "success":
            return True
    return False


def append_run(manifest: dict[str, Any], row: dict[str, Any]) -> None:
    manifest.setdefault("runs", []).append(row)
