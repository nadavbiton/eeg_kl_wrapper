from __future__ import annotations

from pathlib import Path

import pandas as pd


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

