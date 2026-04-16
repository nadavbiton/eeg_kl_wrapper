from __future__ import annotations

import argparse
import shutil
import time
from dataclasses import asdict
from pathlib import Path

from .config import WrapperConfig
from .discovery import build_combo_index, discover_data_entries, discovered_choices
from .manifest import append_run, is_success, load_manifest, save_manifest
from .models import RunCombo, RunKey
from .outputs import collect_run_outputs
from .run2passes import enforce_run_config, run_sequence
from .selection import prompt_multi_select
from .staging import find_config_files, find_data_file, find_taks, stage_run_inputs
from .validation import validate_output_consistency


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="EEG KL wrapper for 2-pass runs")
    parser.add_argument("--config", type=Path, default=Path(__file__).resolve().parents[1] / "run_config.json")
    return parser.parse_args()


def ordered_combos(
    combos: set[RunCombo] | list[RunCombo],
    selected_binning: set[str],
    selected_preprocess: set[str],
    selected_windows: set[str],
    selected_patients: set[str],
) -> list[RunCombo]:
    filtered = [
        combo
        for combo in combos
        if combo.binning in selected_binning
        and combo.preprocess in selected_preprocess
        and combo.window in selected_windows
        and combo.patient in selected_patients
    ]
    return sorted(filtered, key=lambda c: (c.binning, c.preprocess, c.window, c.patient))


def _run_label(key: RunKey) -> str:
    return f"{key.binning}|{key.preprocess}|{key.window}|{key.patient}|{key.label}"


def _reset_two_pass_output_dir(two_pass_output_dir: Path) -> None:
    two_pass_output_dir.mkdir(parents=True, exist_ok=True)
    for item in two_pass_output_dir.iterdir():
        if item.is_file() or item.is_symlink():
            item.unlink()
        else:
            shutil.rmtree(item)


def main() -> int:
    args = parse_args()
    cfg = WrapperConfig.load(args.config)

    cfg.output_root.mkdir(parents=True, exist_ok=True)
    manifest_path = cfg.output_root / "manifest.json"
    manifest = load_manifest(manifest_path)

    discovered = discover_data_entries(cfg.data_source_dir)
    if not discovered:
        print("No data files discovered under data_source_dir")
        return 1

    choices = discovered_choices(discovered)
    selected_binning = set(prompt_multi_select("binning", choices["binning"]))
    selected_preprocess = set(prompt_multi_select("preprocess", choices["preprocess"]))
    selected_windows = set(prompt_multi_select("window", choices["window"]))
    selected_patients = set(prompt_multi_select("patient", choices["patient"]))

    combo_index = build_combo_index(discovered)
    combos = ordered_combos(combo_index.keys(), selected_binning, selected_preprocess, selected_windows, selected_patients)

    run_cfg = enforce_run_config(cfg.run_config_path, cfg.input_package_dir)
    two_pass_output_dir = Path(str(run_cfg["output_dir"]))

    def fail_fast(run_key: RunKey, start_ts: float, reason: str) -> None:
        run_label = _run_label(run_key)
        duration = round(time.time() - start_ts, 3)
        print(f"[RUN END] run={run_label} status=failed reason={reason} duration={duration}s")
        raise RuntimeError(f"[HardError] {reason} | run_id={run_key.as_id()}")

    for combo in combos:
        labels_present = combo_index.get(combo, set())
        for label in ["0", "1"]:
            key = RunKey(combo.binning, combo.preprocess, combo.window, combo.patient, label)
            run_id = key.as_id()
            run_label = _run_label(key)
            run_output_dir = cfg.output_root / key.binning / key.preprocess / f"{key.patient}_{key.window}_{key.label}"
            run_log_path = run_output_dir / "logs" / "two_passes.log"

            if is_success(manifest, run_id):
                print(f"[RUN SKIP] run={run_label} reason=already successful in manifest")
                continue

            print(f"[RUN START] run={run_label}")

            if label not in labels_present:
                fail_fast(key, time.time(), "missing label data")

            start = time.time()
            data_file = find_data_file(cfg.data_source_dir, key)
            configs = find_config_files(cfg.batch_configs_source_dir, key)
            taks = find_taks(cfg.taks_source_dir, key)

            if data_file is None:
                fail_fast(key, start, "missing data file")
            if not configs:
                fail_fast(key, start, "no matching batch configs")
            if len(taks) != 240:
                fail_fast(key, start, f"expected 240 taks, got {len(taks)}")

            print(f"[COPY DATA START] run={run_label} file={data_file.name}")
            print(f"[COPY CONFIG START] run={run_label} count={len(configs)}")
            print(f"[COPY TAKS START] run={run_label} count={len(taks)}")
            stage_run_inputs(cfg.input_package_dir, data_file, configs, taks)
            print(f"[COPY DATA END] run={run_label} copied=1")
            print(f"[COPY CONFIG END] run={run_label} copied={len(configs)}")
            print(f"[COPY TAKS END] run={run_label} copied={len(taks)}")
            _reset_two_pass_output_dir(two_pass_output_dir)

            proc = run_sequence(
                cfg.kl_2_passes_project_dir,
                run_label=run_label,
                log_path=run_log_path,
            )

            if proc.returncode != 0:
                duration = round(time.time() - start, 3)
                print(f"[RUN END] run={run_label} status=failed reason=2-pass sequence exit code {proc.returncode} duration={duration}s")
                raise RuntimeError(f"[HardError] 2-pass sequence exit code {proc.returncode} | run_id={run_id}")

            warnings = collect_run_outputs(two_pass_output_dir, run_output_dir)
            validation_errors = validate_output_consistency(run_output_dir)
            if validation_errors:
                reason = f"output validation failed: {'; '.join(validation_errors[:3])}"
                fail_fast(key, start, reason)

            duration = round(time.time() - start, 3)
            append_run(
                manifest,
                {
                    "run_id": run_id,
                    "status": "success",
                    "reason": "completed",
                    "duration_seconds": duration,
                    "copied_batch_configs": len(configs),
                    "warnings": warnings,
                    "output_dir": str(run_output_dir),
                    "two_passes_log_path": str(run_log_path),
                    **asdict(key),
                },
            )

            save_manifest(manifest_path, manifest)
            print(f"[RUN END] run={run_label} status=success duration={duration}s output={run_output_dir}")

    save_manifest(manifest_path, manifest)
    print(f"Done. Manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
