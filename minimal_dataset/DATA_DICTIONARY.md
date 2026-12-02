# Data dictionary

## Physical windows

- POA is plane-of-array irradiance. PVDAQ supplies measured array POA. Xianghe and Tateno supply station measurements used for transposed POA. Desert Rock and Penn State use measured global horizontal irradiance (GHI) in the primary physical-window comparison.
- `hour_utc` identifies the analysis hour and `source_hour` retains the archived clock label for PVDAQ. Read the associated time-basis field before comparing clock interpretations. The appendix clock check compares the source label with the provider UTC timestamp.
- Irradiance fields marked `Wm2`, `wm2` or `w_m2` are in watts per square metre. The inclusion unit is a complete daylight hour with 60 valid minute readings.
- `eligible` in the hourly classification means the 60-minute mean meets the irradiance threshold. `initial` and `flexible` indicate continuous qualification at minute 0 and at any allowed start, respectively. For 15 minutes the physical search considers starts from minute 0 through minute 45.
- `initial_unavailable` is the number of mean-qualified hours with no scheduled window. `recovered` is the subset of these with a flexible window. `unresolved` is the rest. `additional` or `hidden` counts mean-below-threshold hours with a flexible window. The local-day table calls the initial-unavailable count `scheduled_false`.
- `earliest_start_min`, `earliest_feasible_start_min` and `wait_min` are minutes after the hour boundary. Recovery percentages use initially unavailable hours as the denominator. The Fig. 6 interval is the 2.5th–97.5th percentile range of a ratio of resampled totals, with 2,000 within-site local-date block draws.

## ERA5 bridge

- `station_hour_mean_wm2` is the hourly mean from the measured minute POA series. `product_hour_mean_wm2` is hourly ERA5 irradiance transposed to the same array plane. The product supplies previous-hour means. `era5_interval_end_utc` records the product interval end.
- `minute_clock` identifies the minute alignment branch. `hour_utc` refers to the aligned join key. `scope` distinguishes the full branch, a common-hour comparison or the provider-verified date.
- `MAE_Wm2` is mean absolute matched-hour irradiance error. The design evaluates hourly screening against continuously qualifying measured windows in the same hour.

## Probability forecasts

- Filter `lightgbm_candidate_predictions/` to `valid_history & full_realized` to recover the scored cohort. `utc` is the candidate start and `local_day` is the resampling block. `run_minutes` is the observed uninterrupted run from the candidate start with GHI at or above 600 W m⁻², capped at 60.
- `p5`, `p10`, `p15`, `p30` and `p60` are calibrated probabilities for the corresponding task duration in minutes. For a task of length L, the observed event equals one when `run_minutes >= L`. The probability equals the sum of duration classes whose lower bound is at least L. Brier score averages squared probability error over candidates.
- `count` identifies the number of predictions in a probability bin. `observed_positive_count` counts realized positive events in that bin. `n` denotes scored candidates in forecast and ablation tables. The feature registry defines A0–A3, with each added input block included cumulatively. `gain` is A0 Brier minus the indicated group Brier. Weight each daily mean by its daily candidate count to recover the reported pooled score.

## Start replay

- A job is a site and UTC hour with 31 candidate starts (minutes 0–30) and complete realized data for every candidate. The policy allows at most one start and requires completion within the hour. The shown frozen threshold is 0.80 for the 15-minute task. A candidate needs at least 54 valid observations in the relevant 60-minute history.
- `issue` is the release time. At candidate time t, a measurement interval beginning at s becomes visible at s + 1 minute + additional delay. `delay` is the assumed additional delay in minutes.
- `oracle` or `oracle_opportunities` denotes an independently scored job with at least one continuously qualifying window within the allowable action domain. `started` and `starts` denote actual attempts in the replay. `success` or `captured` denotes a qualifying attempt. `failed` or `false_start` counts an attempted start that did not qualify. Capture divides successful attempts by feasible jobs. False-start rate divides failed attempts by attempted starts.
- `verify` denotes a verification recommendation. `unavailable` is the no-attempt, no-verification terminal outcome. `wait_min` records minutes from release to first attempt or expiry. A `scheduled_minute` of -1 means that no start occurred.
- The paired-policy table (`fig13_paired_task_records.csv`) uses `_rule` for the recent-minimum rule and `_model` for frozen LightGBM. Its 7,542 jobs are the native zero-delay population.
- In the delay comparison, `valid_minutes` is the number of valid observations at job release. `stratum` groups those counts as 60, 54–59, or 0–53. The 7,510 common jobs are the intersection across 0, 2 and 5 minutes of delay by site and UTC hour. Observed opportunity labels are identical across delays. The zero-delay history table in Fig. 16 uses this common cohort.
- The illustrated Desert Rock job is released at 17:00 UTC on 8 October 2022. The recorded recommendation occurs at 17:13 UTC. The accompanying post-start window is a retrospective irradiance check over minutes +13 through +27 inclusive.

## Additional row-level tables in this release

| Table | Key fields and scope |
| --- | --- |
| `03_forecast/lightgbm_candidate_predictions/` | All 241,987 archived candidates. `site` and `utc` identify the candidate. `full_realized` and `valid_history` define the score mask. `run_minutes` is −1 for incomplete realized outcomes. `joint` denotes the observed two-window event. `label` is the duration class, with −1 for an incomplete horizon. `q0`–`q5` are the class probabilities in increasing duration order, and `p5`–`p60` are the corresponding tail queries. Original raw-derived last-value and recent-minimum feature columns are omitted. The five task lengths are 5, 10, 15, 30 and 60 minutes. |
| `03_forecast/ablation_paired_predictions/` | All 234,266 candidates scored on the common 15-minute event for A0–A3. `probability_A*` and `squared_error_A*` denote the forecast and squared error. `observed_label` is the realized common event. |
| `04_start_replay/native_delay_*/online_ledger/` | Archived 15-minute per-job records for all reported methods at each native delay. A row is keyed by site, UTC release and method for the archived selected comparison. `risk_target` is the calibration budget. Its blank value identifies the direct scheduled/latest/recent-minimum rules. `attempted_minutes` is a replay proxy. At each delay, the associated decision summary contains the formal risk-grid and duration comparisons. |
| `04_start_replay/fig16_observation_coverage/` | All candidate times and observed history coverage for the three delays. `coverage` is `valid_minutes / 60`. `trailing_missing_min` counts consecutive missing minutes at the end of history. `last_valid_interval_start_age_min` is minutes to the last valid interval start and is blank when history has none. `common_scored_job` identifies the matched Figure 16 cohort. |
| `04_start_replay/paired_delay_jobs.csv` | 22,530 records for 7,510 common jobs with one record per delay. `valid_minutes` describes release-time coverage and `stratum` groups this count. The 32 excluded zero-delay-only jobs lack the earliest candidate minutes after delaying observations at the beginning of a UTC monthly segment. |

The operating-point tables distinguish the probability threshold from the calibration risk target. Summary rows with no attempted or feasible jobs may have blank rate fields. Point estimates, confidence limits and seeds are stored separately where recorded in the figure evidence. The source columns in `MANIFEST.csv` are identifiers relative to the study workspace, and the registry URLs provide the publicly downloadable inputs.
