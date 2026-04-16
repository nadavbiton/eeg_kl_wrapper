from pathlib import Path

from EEG_kl_wrapper.outputs import collect_run_outputs


def _touch(path: Path, content: str = "x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_output_packaging_moves_support_maps_and_union_and_zips_archive(tmp_path: Path):
    src = tmp_path / "two_pass_output"
    _touch(src / "archive" / "pass_1" / "a.txt")
    _touch(src / "archive" / "pass_2" / "b.txt")
    _touch(src / "candidates_union.csv")
    _touch(src / "patterns_support_tot_pop.csv")
    _touch(src / "results_hz_tot_pop.csv")
    _touch(src / "sequence_result.json")
    _touch(src / "pattern_support_by_batch.json")
    _touch(src / "pattern_hz_by_batch.json")

    dst = tmp_path / "wrapped"
    warnings = collect_run_outputs(src, dst)

    assert warnings == []
    assert (dst / "archive.zip").exists()
    assert not (dst / "archive").exists()
    assert not (dst / "candidates_union.csv").exists()
    assert not (dst / "pattern_support_by_batch.json").exists()
    assert not (dst / "pattern_hz_by_batch.json").exists()
