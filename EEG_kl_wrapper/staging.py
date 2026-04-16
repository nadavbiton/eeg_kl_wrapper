from __future__ import annotations

import re
import shutil
from pathlib import Path

from .models import RunKey


def ensure_clean_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    for item in path.iterdir():
        if item.is_file() or item.is_symlink():
            item.unlink()
        else:
            shutil.rmtree(item)


def find_data_file(data_source_dir: Path, key: RunKey) -> Path | None:
    target_name = f"{key.patient}_{key.preprocess}_{key.window}_{key.label}.csv.gz"
    root = data_source_dir / key.binning / key.preprocess
    if not root.exists():
        return None
    direct = root / target_name
    if direct.exists():
        return direct
    matches = sorted(root.rglob(target_name))
    if matches:
        return matches[0]
    return None


def find_config_files(batch_configs_source_dir: Path, key: RunKey) -> list[Path]:
    pattern = re.compile(
        rf"^{re.escape(key.patient)}_{re.escape(key.preprocess)}_{re.escape(key.window)}_{re.escape(key.label)}_batch_.*\.json$",
        re.IGNORECASE,
    )
    # Prefer scoping lookup to the active binning to avoid cross-binning matches
    # (for example: eqd/ewd/gmm/kmeans files being included in a tail run).
    # Fallback to flat-root lookup for legacy layouts used in tests/older data.
    search_root = batch_configs_source_dir / key.binning
    if search_root.exists():
        matches = [p for p in search_root.rglob("*.json") if pattern.match(p.name)]
    else:
        matches = [p for p in batch_configs_source_dir.rglob("*.json") if pattern.match(p.name)]
    return sorted(matches)


def _matches_raw(name_up: str, key: RunKey) -> bool:
    return (
        name_up.startswith(f"RAW_CONCEPTS_{key.patient.upper()}_")
        and f"_{key.window.upper()}_" in name_up
        and name_up.endswith(f"_{key.preprocess.upper()}.XML")
    )


def _matches_state_or_trend(name_up: str, key: RunKey, prefix: str) -> bool:
    return (
        name_up.startswith(f"{prefix}_{key.patient.upper()}_")
        and f"_{key.window.upper()}_" in name_up
        and f"_{key.preprocess.upper()}_" in name_up
        and f"_{key.binning.upper()}_" in name_up
    )


def find_taks(taks_source_dir: Path, key: RunKey) -> list[Path]:
    matches: list[Path] = []
    root = taks_source_dir / key.binning / key.preprocess
    if not root.exists():
        return matches
    for path in root.rglob("*.xml"):
        n = path.name.upper()
        if _matches_raw(n, key):
            matches.append(path)
            continue
        if _matches_state_or_trend(n, key, "STATES"):
            matches.append(path)
            continue
        if _matches_state_or_trend(n, key, "TRENDS"):
            matches.append(path)
            continue
    return sorted(matches)


def stage_run_inputs(input_package_dir: Path, data_file: Path, configs: list[Path], taks: list[Path]) -> None:
    data_dir = input_package_dir / "data"
    cfg_dir = input_package_dir / "batch_configs"
    tak_dir = input_package_dir / "taks"

    ensure_clean_dir(data_dir)
    ensure_clean_dir(cfg_dir)
    ensure_clean_dir(tak_dir)

    shutil.copy2(data_file, data_dir / data_file.name)
    for cfg in configs:
        shutil.copy2(cfg, cfg_dir / cfg.name)
    for tak in taks:
        shutil.copy2(tak, tak_dir / tak.name)
