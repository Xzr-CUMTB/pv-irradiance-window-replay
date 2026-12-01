# Resolving sub-hourly irradiance windows for photovoltaic infrared inspection

Experimental reproduction code for the study of continuous irradiance windows and minute-by-minute inspection start decisions.

| Study component | Code | Generated tables under `outputs/P07/A/` |
| --- | --- | --- |
| Same-source hourly means, continuous windows and recoverable starts | `P07/A_radiation/windows.py` | `mechanism_windows.csv`, `window_delay.csv`, `mechanism_day_intervals.csv` |
| Hourly ERA5 pairing with minute observations and PVDAQ clock sensitivity | `P07/A_radiation/bridge.py`, `clock_probe.py` | `bridge_summary.csv`, `bridge_clock_common.csv` |
| Duration and joint-window forecasts, calibrated checkpoints, hourly decisions and paired day-block intervals | `P07/A_radiation/online.py`, `online_data.py`, `online_models.py`, `online_audit.py` | `prediction_metrics.csv`, `prediction_reliability.csv`, `online_decisions.csv`, `online_ledger.csv`, `online_day_intervals.csv` |

## Run the experiments

Python 3.9–3.11 with the pinned dependencies is recommended. Run the commands at the repository root. The supplied frozen models run on CPU. Full data processing uses several hundred MB of disk space for archives and derived data.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s P07/A_radiation -p "test_*.py"
python reproduce.py all --latency-sensitivity
```

`python reproduce.py data` downloads and builds the inputs once. `python reproduce.py experiments` reuses prepared inputs and evaluates the frozen models. `python check_results.py` checks the key reported counts and forecast scores against the generated tables. Re-run the tests after the data and window tables are available to include the measured-witness test.

For a fresh fit, use `python reproduce.py experiments --retrain --latency-sensitivity` after preparing data. Model weights and replay tables are written to separate output folders. Training uses CUDA when available. GRU retraining can vary with the platform and device arithmetic, so the supplied frozen checkpoints reproduce the reported operating point. The training and calibration periods belong to Xianghe. Tateno, Desert Rock and Penn State supply distinct evaluation records. The original legacy GRU is evaluated with its frozen parameters and original 15-minute and paired-window scope.

## Data and replay clock

The two input registries enumerate the exact archive objects used, their public URLs, assigned roles and integrity checks. The download command verifies the scientific payload of Open-Meteo responses after removing server processing time. For cached official files, pass `--source-cache /path/to/cache`; the relative paths are listed in the registries. A content mismatch stops the run and identifies the affected source. The archive objects retain their providers' terms.

- BSRN Xianghe and Tateno minute observations are obtained through the PANGAEA DOI links in [the BSRN registry](inputs/bsrn_sources.csv).
- NOAA SURFRAD, DOE/NREL PVDAQ System 4 and hourly ERA5 via Open-Meteo are obtained through [the archive registry](inputs/archive_sources.csv). The PVDAQ geometry config records the fixed array plane. The 8 July 2021 provider Parquet file is the independent UTC clock check.
- The primary physical window is 15 minutes at or above 600 W m⁻², with a possible start at minute 0–45 of a complete hour. The GHI decision replay permits one attempt and a start at minute 0–30. At least 54 of the last 60 completed observations must be visible at a candidate start. Future readings are used to score realized outcomes. See [the replay protocol](P07/A_radiation/online_protocol.json) and [the physical analysis protocol](P07/A_radiation/metadata_roles.json).
