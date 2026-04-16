import subprocess
from pathlib import Path

from EEG_kl_wrapper import run2passes


class _FakePopen:
    def __init__(self, *args, **kwargs):
        self.args = args[0]
        self.returncode = 0
        self._poll_calls = 0
        out = kwargs.get("stdout")
        if out is not None:
            out.write("line1\nline2\n")
            out.flush()

    def poll(self):
        self._poll_calls += 1
        if self._poll_calls < 3:
            return None
        return self.returncode

    def wait(self):
        return self.returncode


def test_run_sequence_capture_and_log(monkeypatch, capsys, tmp_path: Path):
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: _FakePopen(*a, **k))
    monkeypatch.setattr(run2passes.time, "sleep", lambda *_args, **_kwargs: None)

    kl_proj = tmp_path / "kl_2_passes_batch_run"
    kl_proj.mkdir(parents=True)
    log_path = tmp_path / "run" / "logs" / "two_passes.log"
    result = run2passes.run_sequence(
        kl_proj,
        run_label="tail|interpolate|after|S101|0",
        log_path=log_path,
    )

    out = capsys.readouterr().out
    assert "[2-PASSES START]" in out
    assert "[2-PASSES END]" in out
    assert result.returncode == 0
    assert "line1" in result.stdout
    assert result.stderr == ""
    assert log_path.exists()
