from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class WrapperConfig:
    kl_2_passes_project_dir: Path
    data_source_dir: Path
    batch_configs_source_dir: Path
    taks_source_dir: Path
    output_root: Path

    @property
    def run_config_path(self) -> Path:
        return self.kl_2_passes_project_dir / "run_config.json"

    @property
    def input_package_dir(self) -> Path:
        return self.kl_2_passes_project_dir / "input_package"

    @staticmethod
    def load(config_path: Path) -> "WrapperConfig":
        raw = json.loads(config_path.read_text(encoding="utf-8-sig"))
        kl_project = Path(str(raw["kl_2_passes_project_dir"]))
        data_source_dir = Path(str(raw["data_source_dir"]))
        batch_configs_source_dir = Path(str(raw["batch_configs_source_dir"]))
        taks_source_dir = Path(str(raw["taks_source_dir"]))
        output_root = Path(str(raw.get("output_root", Path(__file__).resolve().parent / "output")))
        return WrapperConfig(
            kl_2_passes_project_dir=kl_project,
            data_source_dir=data_source_dir,
            batch_configs_source_dir=batch_configs_source_dir,
            taks_source_dir=taks_source_dir,
            output_root=output_root,
        )
