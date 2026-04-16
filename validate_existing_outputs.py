from __future__ import annotations

import argparse
import csv
import re
import time
from pathlib import Path

from EEG_kl_wrapper.config import WrapperConfig
from EEG_kl_wrapper.validation import validate_output_consistency


RUN_DIR_RE = re.compile(r"^(?P<patient>[^_]+)_(?P<window>before|after)_(?P<label>[01])$", re.IGNORECASE)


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
