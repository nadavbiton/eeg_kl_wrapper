import json
from pathlib import Path

import pytest

from EEG_kl_wrapper import cli


def _touch(path: Path, content: str = "x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _write_minimal_valid_two_pass_output(two_pass_output: Path):
    _touch(two_pass_output / "archive" / "x.txt")
    _touch(two_pass_output / "candidates_union.csv")
    _touch(two_pass_output / "pattern_support_by_batch.json", "{}")
    _touch(two_pass_output / "pattern_hz_by_batch.json", "{}")
    _touch(two_pass_output / "sequence_result.json", "{}")
    _touch(
        two_pass_output / "patterns_support_tot_pop.csv",
        "pattern_name,supporting_entities_count,total_entities,vertical_support\nP1,1,1,1.0\n",
    )
    _touch(
        two_pass_output / "results_hz_tot_pop.csv",
        "batch_id,id,P1\nB1,101,0.8\n",
    )


def test_cli_smoke(monkeypatch, tmp_path: Path, capsys):
    wrapper_root = tmp_path / "wrapper"
    kl_proj = tmp_path / "kl_2_passes_batch_run"
    kl_proj.mkdir(parents=True)

    data_src = tmp_path / "data_src"
    cfg_src = tmp_path / "cfg_src"
    tak_src = tmp_path / "tak_src"

    _touch(data_src / "tail" / "interpolate" / "S101_interpolate_after_0.csv.gz")
    _touch(data_src / "tail" / "interpolate" / "S101_interpolate_after_1.csv.gz")
    _touch(cfg_src / "S101_interpolate_after_0_batch_1.json")
    _touch(cfg_src / "S101_interpolate_after_1_batch_1.json")
    for i in range(80):
        _touch(tak_src / "tail" / "interpolate" / f"RAW_CONCEPTS_S101_A{i}_after_alpha_INTERPOLATE.xml")
        _touch(tak_src / "tail" / "interpolate" / f"STATES_S101_A{i}_after_alpha_INTERPOLATE_tail_state.xml")
        _touch(tak_src / "tail" / "interpolate" / f"TRENDS_S101_A{i}_after_alpha_INTERPOLATE_tail_trend.xml")

    two_pass_output = tmp_path / "two_pass_output"
    _write_minimal_valid_two_pass_output(two_pass_output)

    run_config_path = kl_proj / "run_config.json"
    run_config_path.write_text(
        json.dumps(
            {
                "mode": "run_pass_2",
                "input_package_dir": str(kl_proj / "input_package"),
                "output_dir": str(two_pass_output),
                "candidatecount_domain_name": "S101",
                "use_fast_count_engine": False,
            }
        ),
        encoding="utf-8",
    )

    cfg = {
        "kl_2_passes_project_dir": str(kl_proj),
        "data_source_dir": str(data_src),
        "batch_configs_source_dir": str(cfg_src),
        "taks_source_dir": str(tak_src),
        "output_root": str(wrapper_root / "output"),
    }
    cfg_path = wrapper_root / "run_config.json"
    cfg_path.parent.mkdir(parents=True)
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8")

    answers = iter(["all", "all", "all", "all"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))

    class DummyProc:
        returncode = 0
        stdout = "ok"
        stderr = ""

    def _fake_run_sequence(*_args, **kwargs):
        _write_minimal_valid_two_pass_output(two_pass_output)
        log_path = kwargs.get("log_path")
        if log_path is not None:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text("ok\n", encoding="utf-8")
        return DummyProc()

    monkeypatch.setattr(cli, "run_sequence", _fake_run_sequence)
    monkeypatch.setattr(cli, "parse_args", lambda: type("Args", (), {"config": cfg_path})())

    code = cli.main()
    assert code == 0
    out = capsys.readouterr().out
    assert "[RUN START]" in out
    assert "[COPY DATA START]" in out
    assert "[COPY CONFIG END]" in out
    assert "[RUN END]" in out
    manifest_path = wrapper_root / "output" / "manifest.json"
    assert manifest_path.exists()
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert any(row.get("status") == "success" for row in payload.get("runs", []))
    success_rows = [row for row in payload.get("runs", []) if row.get("status") == "success"]
    assert success_rows
    assert Path(success_rows[0]["two_passes_log_path"]).exists()


def test_cli_fails_when_taks_not_240(monkeypatch, tmp_path: Path):
    wrapper_root = tmp_path / "wrapper"
    kl_proj = tmp_path / "kl_2_passes_batch_run"
    kl_proj.mkdir(parents=True)

    data_src = tmp_path / "data_src"
    cfg_src = tmp_path / "cfg_src"
    tak_src = tmp_path / "tak_src"

    _touch(data_src / "tail" / "interpolate" / "S101_interpolate_after_0.csv.gz")
    _touch(cfg_src / "S101_interpolate_after_0_batch_1.json")
    for i in range(30):
        _touch(tak_src / "tail" / "interpolate" / f"RAW_CONCEPTS_S101_A{i}_after_alpha_INTERPOLATE.xml")
        _touch(tak_src / "tail" / "interpolate" / f"STATES_S101_A{i}_after_alpha_INTERPOLATE_tail_state.xml")
        _touch(tak_src / "tail" / "interpolate" / f"TRENDS_S101_A{i}_after_alpha_INTERPOLATE_tail_trend.xml")

    run_config_path = kl_proj / "run_config.json"
    run_config_path.write_text(
        json.dumps(
            {
                "mode": "run_pass_2",
                "input_package_dir": str(kl_proj / "input_package"),
                "output_dir": str(tmp_path / "two_pass_output"),
                "candidatecount_domain_name": "S101",
                "use_fast_count_engine": False,
            }
        ),
        encoding="utf-8",
    )

    cfg = {
        "kl_2_passes_project_dir": str(kl_proj),
        "data_source_dir": str(data_src),
        "batch_configs_source_dir": str(cfg_src),
        "taks_source_dir": str(tak_src),
        "output_root": str(wrapper_root / "output"),
    }
    cfg_path = wrapper_root / "run_config.json"
    cfg_path.parent.mkdir(parents=True)
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8")

    answers = iter(["all", "all", "all", "all"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    monkeypatch.setattr(
        "EEG_kl_wrapper.cli.run_sequence",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("run_sequence should not be called")),
    )
    monkeypatch.setattr(cli, "parse_args", lambda: type("Args", (), {"config": cfg_path})())

    with pytest.raises(RuntimeError, match="expected 240 taks, got 90"):
        cli.main()

    manifest_path = wrapper_root / "output" / "manifest.json"
    if manifest_path.exists():
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
        assert payload.get("runs", []) == []
