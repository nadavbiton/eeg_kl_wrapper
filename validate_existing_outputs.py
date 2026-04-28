from __future__ import annotations

import argparse
import csv
import re
import time
from pathlib import Path

from EEG_kl_wrapper.config import WrapperConfig
import pandas as pd


RUN_DIR_RE = re.compile(r"^(?P<patient>[^_]+)_(?P<window>before|after)_(?P<label>[01])$", re.IGNORECASE)
class OutputValidationError(RuntimeError):
    pass


def _load_patterns(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    required = {"pattern_name", "supporting_entities_count"}
    missing = required - set(df.columns)
    if missing:
        raise OutputValidationError(f"missing columns in {path}: {sorted(missing)}")

    out = df[["pattern_name", "supporting_entities_count"]].copy()
    out["pattern_name"] = out["pattern_name"].astype(str)
    out["supporting_entities_count"] = pd.to_numeric(out["supporting_entities_count"], errors="raise")
    return out


def _load_results_presence(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "id" not in df.columns:
        raise OutputValidationError(f"missing 'id' column in {path}")

    pattern_cols = [c for c in df.columns if c not in {"id", "batch_id"}]
    if not pattern_cols:
        raise OutputValidationError(f"no pattern columns found in {path}")

    matrix = df[pattern_cols].apply(pd.to_numeric, errors="raise")
    return matrix.gt(0)


def validate_output_consistency(run_output_dir: Path) -> list[str]:
    patterns_path = run_output_dir / "patterns_support_tot_pop.csv"
    results_path = run_output_dir / "results_hz_tot_pop.csv"

    errors: list[str] = []
    if not patterns_path.exists():
        errors.append(f"missing {patterns_path}")
    if not results_path.exists():
        errors.append(f"missing {results_path}")
    if errors:
        return errors

    try:
        patterns_df = _load_patterns(patterns_path)
        presence = _load_results_presence(results_path)
    except Exception as exc:  # noqa: BLE001
        return [str(exc)]

    patterns_set = set(patterns_df["pattern_name"].astype(str))
    results_set = set(str(c) for c in presence.columns)

    only_in_patterns = sorted(patterns_set - results_set)
    only_in_results = sorted(results_set - patterns_set)
    if only_in_patterns:
        errors.append(f"patterns only in patterns_support_tot_pop.csv (sample): {only_in_patterns[:5]}")
    if only_in_results:
        errors.append(f"patterns only in results_hz_tot_pop.csv (sample): {only_in_results[:5]}")

    shared = sorted(patterns_set & results_set)

    presence_counts = presence[shared].sum(axis=0).astype(int)
    support_counts = (
        patterns_df[patterns_df["pattern_name"].isin(shared)]
        .set_index("pattern_name")["supporting_entities_count"]
        .astype(int)
    )

    mismatches: list[str] = []
    for pattern in shared:
        expected = int(support_counts.get(pattern, -1))
        got = int(presence_counts.get(pattern, -1))
        if expected != got:
            mismatches.append(f"{pattern}: support_count={expected} presence_count={got}")

    if mismatches:
        errors.append(f"support/presence mismatches (sample): {mismatches[:5]}")

    return errors


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="One-time retro validator for wrapper outputs")
    parser.add_argument("--config", type=Path, default=Path(__file__).resolve().parent / "run_config.json")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--binning", type=str, default="all", help="Comma-separated values or 'all'")
    parser.add_argument("--preprocess", type=str, default="all", help="Comma-separated values or 'all'")
    parser.add_argument("--patient", type=str, default="all", help="Comma-separated values or 'all'")
    parser.add_argument("--window", type=str, default="all", help="Comma-separated values or 'all' (before/after)")
    parser.add_argument("--label", type=str, default="all", help="Comma-separated values or 'all' (0/1)")
    return parser.parse_args()


def _parse_filter(raw: str) -> set[str] | None:
    text = (raw or "").strip()
    if not text or text.lower() == "all":
        return None
    return {x.strip().lower() for x in text.split(",") if x.strip()}


def iter_run_dirs(output_root: Path):
    for binning_dir in sorted([p for p in output_root.iterdir() if p.is_dir()]):
        for preprocess_dir in sorted([p for p in binning_dir.iterdir() if p.is_dir()]):
            for run_dir in sorted([p for p in preprocess_dir.iterdir() if p.is_dir()]):
                m = RUN_DIR_RE.match(run_dir.name)
                if not m:
                    continue
                yield (
                    binning_dir.name,
                    preprocess_dir.name,
                    m.group("patient"),
                    m.group("window").lower(),
                    m.group("label"),
                    run_dir,
                )


def _allowed(value: str, selected: set[str] | None) -> bool:
    if selected is None:
        return True
    return value.lower() in selected


def main() -> int:
    args = parse_args()
    cfg = WrapperConfig.load(args.config)
    out_path = args.out or (cfg.output_root / "retro_validation_summary.csv")

    binning_filter = _parse_filter(args.binning)
    preprocess_filter = _parse_filter(args.preprocess)
    patient_filter = _parse_filter(args.patient)
    window_filter = _parse_filter(args.window)
    label_filter = _parse_filter(args.label)

    selected_runs = [
        item
        for item in iter_run_dirs(cfg.output_root)
        if _allowed(item[0], binning_filter)
        and _allowed(item[1], preprocess_filter)
        and _allowed(item[2], patient_filter)
        and _allowed(item[3], window_filter)
        and _allowed(item[4], label_filter)
    ]

    total = len(selected_runs)
    if total == 0:
        print("No runs matched filters; nothing to validate.")
        return 0

    rows: list[dict[str, str]] = []
    ok = 0
    failed = 0
    started_all = time.perf_counter()

    for idx, (binning, preprocess, patient, window, label, run_dir) in enumerate(selected_runs, start=1):
        run_id = f"{binning}|{preprocess}|{patient}_{window}_{label}"
        started = time.perf_counter()
        errors = validate_output_consistency(run_dir)
        elapsed = round(time.perf_counter() - started, 3)

        if errors:
            failed += 1
            status = "failed_validation"
            reason = " ; ".join(errors)
        else:
            ok += 1
            status = "success"
            reason = "validated"

        rows.append(
            {
                "run_id": run_id,
                "status": status,
                "reason": reason,
                "run_dir": str(run_dir),
                "elapsed_seconds": str(elapsed),
            }
        )

        print(f"[{idx}/{total}] status={status} run={run_id} elapsed={elapsed}s")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["run_id", "status", "reason", "run_dir", "elapsed_seconds"],
        )
        writer.writeheader()
        writer.writerows(rows)

    total_elapsed = round(time.perf_counter() - started_all, 3)
    print(f"Retro validation done. success={ok} failed={failed} total={ok + failed} elapsed={total_elapsed}s")
    print(f"Summary CSV: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

