from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .models import RunCombo


DATA_RE = re.compile(
    r"^(?P<patient>S\d{3})_(?P<preprocess>[^_]+)_(?P<window>before|after)_(?P<label>[01])\.csv\.gz$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class DiscoveredData:
    binning: str
    preprocess: str
    patient: str
    window: str
    label: str
    path: Path


def parse_data_filename(name: str) -> tuple[str, str, str, str] | None:
    m = DATA_RE.match(name)
    if not m:
        return None
    return (m.group("patient"), m.group("preprocess"), m.group("window").lower(), m.group("label"))


def discover_data_entries(data_root: Path) -> list[DiscoveredData]:
    items: list[DiscoveredData] = []
    for file_path in sorted(data_root.rglob("*.csv.gz")):
        parsed = parse_data_filename(file_path.name)
        if not parsed:
            continue
        rel = file_path.relative_to(data_root)
        parts = rel.parts
        if len(parts) < 3:
            continue
        binning = parts[0]
        preprocess_dir = parts[1]
        patient, preprocess_name, window, label = parsed
        if preprocess_dir != preprocess_name:
            continue
        items.append(
            DiscoveredData(
                binning=binning,
                preprocess=preprocess_dir,
                patient=patient,
                window=window,
                label=label,
                path=file_path,
            )
        )
    return items


def discovered_choices(items: list[DiscoveredData]) -> dict[str, list[str]]:
    return {
        "binning": sorted({i.binning for i in items}),
        "preprocess": sorted({i.preprocess for i in items}),
        "window": [w for w in ["before", "after"] if w in {i.window for i in items}],
        "patient": sorted({i.patient for i in items}),
    }


def build_combo_index(items: list[DiscoveredData]) -> dict[RunCombo, set[str]]:
    index: dict[RunCombo, set[str]] = {}
    for i in items:
        combo = RunCombo(i.binning, i.preprocess, i.window, i.patient)
        index.setdefault(combo, set()).add(i.label)
    return index
