from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RunKey:
    binning: str
    preprocess: str
    window: str
    patient: str
    label: str

    def as_id(self) -> str:
        return "|".join([self.binning, self.preprocess, self.window, self.patient, self.label])


@dataclass(frozen=True)
class RunCombo:
    binning: str
    preprocess: str
    window: str
    patient: str
