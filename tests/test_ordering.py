from EEG_kl_wrapper.cli import ordered_combos
from EEG_kl_wrapper.models import RunCombo


def test_ordered_combos_deterministic():
    combos = {
        RunCombo("tail", "interpolate", "after", "S103"),
        RunCombo("head", "interpolate", "before", "S101"),
        RunCombo("tail", "subset", "before", "S100"),
        RunCombo("tail", "interpolate", "before", "S102"),
    }
    out = ordered_combos(
        combos,
        selected_binning={"head", "tail"},
        selected_preprocess={"interpolate", "subset"},
        selected_windows={"before", "after"},
        selected_patients={"S100", "S101", "S102", "S103"},
    )
    assert out == [
        RunCombo("head", "interpolate", "before", "S101"),
        RunCombo("tail", "interpolate", "after", "S103"),
        RunCombo("tail", "interpolate", "before", "S102"),
        RunCombo("tail", "subset", "before", "S100"),
    ]
