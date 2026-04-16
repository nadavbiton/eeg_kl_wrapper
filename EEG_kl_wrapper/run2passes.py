from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path


def enforce_run_config(run_config_path: Path, input_package_dir: Path) -> dict:
    config = json.loads(run_config_path.read_text(encoding="utf-8-sig"))
    config["mode"] = "full_run"
    config["use_fast_count_engine"] = True
    config["input_package_dir"] = str(input_package_dir)
    run_config_path.write_text(json.dumps(config, indent=4) + "\n", encoding="utf-8")
    return config


def run_sequence(
    kl_project_dir: Path,
    run_label: str,
    log_path: Path,
) -> subprocess.CompletedProcess[str]:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"[2-PASSES START] run={run_label}")
    start = time.monotonic()

    with log_path.open("w", encoding="utf-8", errors="replace") as log_fh:
        proc = subprocess.Popen(
            [sys.executable, "-m", "kl_2_passes_batch_run.run_kl_2_passes_sequence"],
            cwd=str(kl_project_dir.parent),
            stdout=log_fh,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
        )

        while proc.poll() is None:
            time.sleep(0.5)

        returncode = proc.wait()

    elapsed_total = round(time.monotonic() - start, 3)
    print(f"[2-PASSES END] run={run_label} exit={returncode} duration={elapsed_total}s log={log_path}")

    combined = ""
    if log_path.exists():
        combined = log_path.read_text(encoding="utf-8", errors="replace")

    return subprocess.CompletedProcess(
        args=[sys.executable, "-m", "kl_2_passes_batch_run.run_kl_2_passes_sequence"],
        returncode=returncode,
        stdout=combined,
        stderr="",
    )
