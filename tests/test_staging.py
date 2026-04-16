from pathlib import Path

from EEG_kl_wrapper.models import RunKey
from EEG_kl_wrapper.staging import (
    find_config_files,
    find_taks,
    stage_run_inputs,
)


def _touch(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x", encoding="utf-8")


def test_batch_config_completeness_and_copy(tmp_path: Path):
    data_src = tmp_path / "data_src"
    cfg_src = tmp_path / "cfg_src"
    tak_src = tmp_path / "tak_src"
    staging = tmp_path / "input_package"

    _touch(data_src / "tail" / "interpolate" / "S101_interpolate_after_0.csv.gz")
    for idx in [1, 2, 3, 20]:
        _touch(cfg_src / f"S101_interpolate_after_0_batch_{idx}.json")
    # Noise: same patient but wrong label/window/preprocess + different patient
    _touch(cfg_src / "S101_interpolate_after_1_batch_1.json")
    _touch(cfg_src / "S101_interpolate_before_0_batch_1.json")
    _touch(cfg_src / "S101_subset_after_0_batch_1.json")
    _touch(cfg_src / "S102_interpolate_after_0_batch_1.json")
    _touch(tak_src / "tail" / "interpolate" / "RAW_CONCEPTS_S101_CPz_after_alpha_INTERPOLATE.xml")

    key = RunKey("tail", "interpolate", "after", "S101", "0")
    configs = find_config_files(cfg_src, key)
    assert len(configs) == 4
    assert all("S101_interpolate_after_0_batch_" in p.name for p in configs)

    stage_run_inputs(staging, data_src / "tail" / "interpolate" / "S101_interpolate_after_0.csv.gz", configs, [])
    staged = sorted((staging / "batch_configs").glob("*.json"))
    assert len(staged) == 4


def test_tak_matching_and_count(tmp_path: Path):
    data_src = tmp_path / "data_src"
    cfg_src = tmp_path / "cfg_src"
    tak_src = tmp_path / "tak_src"

    _touch(data_src / "tail" / "interpolate" / "S101_interpolate_after_0.csv.gz")
    _touch(cfg_src / "S101_interpolate_after_0_batch_1.json")

    for i in range(80):
        _touch(tak_src / "tail" / "interpolate" / f"RAW_CONCEPTS_S101_A{i}_after_alpha_INTERPOLATE.xml")
        _touch(tak_src / "tail" / "interpolate" / f"STATES_S101_A{i}_after_alpha_INTERPOLATE_tail_state.xml")
        _touch(tak_src / "tail" / "interpolate" / f"TRENDS_S101_A{i}_after_alpha_INTERPOLATE_tail_trend.xml")
    # Noise: should be filtered out by patient/window/preprocess/binning rules
    _touch(tak_src / "tail" / "interpolate" / "RAW_CONCEPTS_S102_A0_after_alpha_INTERPOLATE.xml")
    _touch(tak_src / "tail" / "interpolate" / "RAW_CONCEPTS_S101_A0_before_alpha_INTERPOLATE.xml")
    _touch(tak_src / "tail" / "interpolate" / "RAW_CONCEPTS_S101_A0_after_alpha_SUBSET.xml")
    _touch(tak_src / "tail" / "interpolate" / "STATES_S101_A0_after_alpha_INTERPOLATE_head_state.xml")
    _touch(tak_src / "tail" / "interpolate" / "TRENDS_S101_A0_after_alpha_INTERPOLATE_head_trend.xml")

    key = RunKey("tail", "interpolate", "after", "S101", "0")
    taks = find_taks(tak_src, key)
    assert len(taks) == 240
    names = [p.name for p in taks]
    assert all("S101_" in n for n in names)
    assert all("_after_" in n for n in names)
    assert all("INTERPOLATE" in n for n in names)
    assert all("_head_" not in n for n in names)


