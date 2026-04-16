from pathlib import Path

from EEG_kl_wrapper.manifest import append_run, is_success, load_manifest, save_manifest


def test_manifest_skip_success(tmp_path: Path):
    path = tmp_path / "manifest.json"
    m = load_manifest(path)
    append_run(m, {"run_id": "a|b|c|d|0", "status": "success"})
    save_manifest(path, m)

    loaded = load_manifest(path)
    assert is_success(loaded, "a|b|c|d|0") is True
    assert is_success(loaded, "a|b|c|d|1") is False
