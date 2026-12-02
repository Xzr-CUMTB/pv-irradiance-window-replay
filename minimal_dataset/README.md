# Minimal dataset for Sensors manuscript sensors-4778364

**Predicting Continuous Irradiance Windows for Photovoltaic Infrared Inspection from Minute Sensor Observations**

This release provides the figure data for Figures 1–16, the formal comparisons, documented input sources and evaluation records behind the main findings. The aggregate tables are UTF-8 CSV. Larger tables are losslessly encoded as Parquet and may be distributed across `part_*.parquet` files in one directory. Concatenate all files for that table. All partitions retain row order within the original site or delay group and preserve the recorded numerical values. Use `MANIFEST.csv` to locate each table, its original source, row count, and SHA-256 digest.

| Directory | Manuscript material |
| --- | --- |
| `01_physical_windows` | Figures 1–7. Observed PVDAQ examples, hourly window classifications, waiting budgets, local-day confidence intervals and threshold/duration sensitivities for the five manuscript supports. |
| `02_era5_bridge` | Figure 8. Paired measured and ERA5-derived hourly POA, joint classifications, clock alignment sensitivities and provider UTC cross-checks. |
| `03_forecast` | Figures 9–11 and 15, and Tables 1–3. Six-class and duration-tail predictions, calibration and reliability, complete tabulated model comparisons, and paired candidate-level probabilities for the A0–A3 ablation. |
| `04_start_replay` | Figures 12–16 and Table 4. Formal baselines, selected operating points, threshold scans, paired confidence intervals, native delay ledgers, matched policy and delay jobs, release history, and the worked Desert Rock replay. |
| `05_sources` | Exact public archive URLs and checksums, study protocols, frozen model checksums and calibration metadata. |

`DATA_DICTIONARY.md` defines the signals, probabilities, timestamps, denominators and file formats. `VERIFICATION.csv` records numerical checks against the frozen tables. `SUBMISSION_CHECKS.csv` records comparisons with the submitted manuscript and reconciliations of the archived row-level tables. The archived figures describe irradiance qualification and retrospective policy replay.

## Access to the source observations

- [PANGAEA BSRN Xianghe collection](https://doi.org/10.1594/PANGAEA.931828) and [Tateno collection](https://doi.org/10.1594/PANGAEA.968727)
- [NOAA SURFRAD archive](https://gml.noaa.gov/aftp/data/radiation/surfrad/)
- [DOE/NREL PVDAQ archive](https://doi.org/10.25984/1846021)
- [Open-Meteo ERA5 historical API](https://open-meteo.com/en/docs/historical-weather-api)

The two registries under `05_sources/` identify the exact original observations and hourly product responses, their roles, integrity checks and provider terms. Obtain source archives from the providers under those terms. The observed minute excerpts in this release are from NOAA SURFRAD and PVDAQ System 4 (CC BY 4.0), with archive identifiers and provenance in the registries. BSRN analysis fields in the release are derived window and forecast evaluation quantities.

## Reproduce the analyses

From the root of the GitHub repository, use Python 3.9–3.11 and run:

```sh
python -m pip install -r requirements.txt
python reproduce.py data
python reproduce.py experiments --latency-sensitivity
python check_results.py
```

The commands use the research input registries and existing frozen weights for the core window analysis, the ERA5 bridge, all formal model and policy comparisons, and the 0-, 2- and 5-minute native replays. The included ablation, common-cohort delay and figure-specific records preserve the completed analyses and support independent numerical verification. The trained weights and core code are also available at the [original code commit](https://github.com/Xzr-CUMTB/pv-irradiance-window-replay/tree/fcda48562ebd9e8b897f99587632e217a8e4dd96).

To read a large data table:

```python
from pathlib import Path
import pandas as pd

folder = Path("minimal_dataset/03_forecast/lightgbm_candidate_predictions")
candidates = pd.concat(
    (pd.read_parquet(path) for path in sorted(folder.glob("part_*.parquet"))),
    ignore_index=True,
)
scored = candidates[candidates.valid_history & candidates.full_realized]
```

When working from the editorial ZIP, replace `minimal_dataset` with the folder where its contents were extracted.

## Citation and data availability

Cite the manuscript and the source datasets when reusing the data. Provide the fixed GitHub commit with the dataset link to identify the exact files used. The code, frozen model weights and derived manuscript dataset are publicly available in [this repository](https://github.com/Xzr-CUMTB/pv-irradiance-window-replay).
