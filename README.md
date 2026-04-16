# EEG_kl_wrapper

Interactive wrapper that runs `kl_2_passes_batch_run` over selected EEG run keys.

## Config fields
- `kl_2_passes_project_dir`
- `data_source_dir`
- `batch_configs_source_dir`
- `taks_source_dir`
- `output_root` (optional)

`input_package_dir` is not configured directly. It is always derived as:
`<kl_2_passes_project_dir>/input_package`

## Main behavior
- Discovers runs from `data_source_dir/<binning>/<preprocess>/*.csv.gz`
- Interactive multi-select for binning/preprocess/window/patient
- Runs labels `0` and `1` sequentially
- Stages one run at a time into `<kl_2_passes_project_dir>/input_package/{data,batch_configs,taks}`
- Enforces 240 TAK files per run
- Updates `kl_2_passes_batch_run/run_config.json` with:
  - `mode=full_run`
  - `use_fast_count_engine=true`
- Writes manifest-based resume tracking
- Copies 2-pass outputs and zips archive

## Run
```powershell
python -m EEG_kl_wrapper.cli --config C:\Users\binada\PycharmProjects\EEG_kl_wrapper\run_config.json
```
