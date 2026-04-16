from pathlib import Path

from EEG_kl_wrapper.discovery import discover_data_entries, parse_data_filename, discovered_choices


def test_parse_data_filename():
    assert parse_data_filename("S101_interpolate_after_0.csv.gz") == ("S101", "interpolate", "after", "0")
    assert parse_data_filename("bad.csv") is None
    assert parse_data_filename("A101_interpolate_after_0.csv.gz") is None
    assert parse_data_filename("S10_interpolate_after_0.csv.gz") is None
    assert parse_data_filename("S1001_interpolate_after_0.csv.gz") is None
    assert parse_data_filename("S101_interpolate_middle_0.csv.gz") is None
    assert parse_data_filename("S101_interpolate_after_2.csv.gz") is None


def test_discover_data_entries_and_choices(tmp_path: Path):
    p1 = tmp_path / "data" / "tail" / "interpolate"
    p1.mkdir(parents=True)
    (p1 / "S101_interpolate_after_0.csv.gz").write_text("x")
    (p1 / "S101_interpolate_before_1.csv.gz").write_text("x")

    p2 = tmp_path / "data" / "head" / "subset"
    p2.mkdir(parents=True)
    (p2 / "S102_subset_after_0.csv.gz").write_text("x")
    (p2 / "S103_subset_before_1.csv.gz").write_text("x")

    rows = discover_data_entries(tmp_path / "data")
    assert len(rows) == 4
    c = discovered_choices(rows)
    assert c["binning"] == ["head", "tail"]
    assert c["preprocess"] == ["interpolate", "subset"]
    assert c["window"] == ["before", "after"]
    assert c["patient"] == ["S101", "S102", "S103"]
