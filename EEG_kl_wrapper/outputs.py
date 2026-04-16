from __future__ import annotations

import shutil
from pathlib import Path


EXPECTED_FILES = [
    "candidates_union.csv",
    "patterns_support_tot_pop.csv",
    "results_hz_tot_pop.csv",
    "sequence_result.json",
    "pattern_support_by_batch.json",
    "pattern_hz_by_batch.json",
]

ARCHIVE_ONLY_FILES = [
    "candidates_union.csv",
    "pattern_support_by_batch.json",
    "pattern_hz_by_batch.json",
]


def collect_run_outputs(two_pass_output_dir: Path, dest_dir: Path) -> list[str]:
    warnings: list[str] = []
    dest_dir.mkdir(parents=True, exist_ok=True)

    archive_src = two_pass_output_dir / "archive"
    archive_dst = dest_dir / "archive"
    if archive_src.exists():
        shutil.copytree(archive_src, archive_dst, dirs_exist_ok=True)
    else:
        warnings.append("missing archive directory")

    for name in EXPECTED_FILES:
        src = two_pass_output_dir / name
        if not src.exists():
            warnings.append(f"missing {name}")
            continue
        shutil.copy2(src, dest_dir / name)

    archive_dst.mkdir(parents=True, exist_ok=True)
    for name in ARCHIVE_ONLY_FILES:
        p = dest_dir / name
        if p.exists():
            shutil.move(str(p), str(archive_dst / p.name))

    if archive_dst.exists():
        zip_base = str(dest_dir / "archive")
        shutil.make_archive(zip_base, "zip", root_dir=str(archive_dst))
        shutil.rmtree(archive_dst)

    return warnings
