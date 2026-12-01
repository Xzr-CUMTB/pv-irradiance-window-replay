"""Check the reported main outcomes against tables recomputed from the archived inputs."""
from pathlib import Path
import math
import pandas as pd

OUT = Path(__file__).absolute().parent / "outputs/P07/A"


def one(table, query):
    rows = table.query(query)
    if len(rows) != 1:
        raise ValueError(f"Expected one result for {query!r}; found {len(rows)}")
    return rows.iloc[0]


def expect(actual, reference, name, tolerance=0):
    if not math.isclose(actual, reference, rel_tol=0, abs_tol=tolerance):
        raise ValueError(f"{name}: obtained {actual}, expected {reference}")


def main():
    windows = pd.read_csv(OUT / "mechanism_windows.csv")
    for support, signal, expected in (
        ("BSRN_XIANGHE_044", "scenario_poa_30", (5747, 1429, 307, 30, 277, 181)),
        ("BSRN_TATENO_016", "scenario_poa_30", (4071, 1217, 374, 74, 300, 114)),
        ("NOAA_SURFRAD_DRA", "ghi", (636, 257, 53, 4, 49, 25)),
        ("NOAA_SURFRAD_PSU", "ghi", (597, 105, 38, 6, 32, 20)),
        ("NREL_PVDAQ_4", "measured_poa", (423, 165, 45, 7, 38, 20)),
    ):
        subset = windows.query("support_id == @support and signal == @signal and threshold_w_m2 == 600 and duration_min == 15")
        fixed = one(subset, "window == 'scheduled'")
        movable = one(subset, "window == 'movable_within_hour'")
        actual = (fixed.n, fixed.both_pass + fixed.hourly_only, fixed.hourly_only,
                  movable.hourly_only, movable.recovered, movable.window_only)
        if actual != expected:
            raise ValueError(f"{support}: obtained {actual}, expected {expected}")
    delays = pd.read_csv(OUT / "window_delay.csv")
    recovered = one(delays, "support_id == 'NREL_PVDAQ_4' and signal == 'measured_poa' and label == 'recoverable'")
    expect(recovered["median"], 13.5, "Median recoverable delay")

    bridge = pd.read_csv(OUT / "bridge_summary.csv").query("layer == 'B2'")
    for clock, n, mae in (("archive_label_as_minute_start", 423, 205.84),
                          ("fixed_mst_sensitivity", 437, 122.59),
                          ("provider_utc_verified_day", 14, 108.37)):
        sample = one(bridge, f"minute_clock == {clock!r}")
        expect(sample.n_paired_hours, n, f"{clock} hours")
        expect(sample.MAE_Wm2, mae, f"{clock} MAE", 0.005)
    common = pd.read_csv(OUT / "bridge_clock_common.csv")
    mst = one(common, "b2_utc_clock == 'fixed_mst_sensitivity'")
    expect(mst.n_paired_hours, 423, "Fixed MST common hours")
    expect(mst.MAE_Wm2, 125.44, "Fixed MST common-hour MAE", .005)

    decisions = pd.read_csv(OUT / "online_decisions.csv")
    forecast = pd.read_csv(OUT / "prediction_metrics.csv", dtype={"target": str})
    ledger = pd.read_csv(OUT / "online_ledger.csv")
    counts = ["hourly_scorable", "false_start", "starts", "success", "oracle_opportunities"]
    for site, hourly, brier in (
        ("Xianghe", (4239, 104, 1206, 1102, 1443), .03559),
        ("Tateno", (2543, 93, 634, 541, 785), .04592),
        ("Desert_Rock", (386, 8, 226, 218, 251), .03730),
        ("Penn_State", (374, 15, 65, 50, 96), .04975),
    ):
        filter_ = f"site == {site!r} and method == 'lightgbm'"
        sample = one(decisions, filter_ + " and duration == 15 and risk_target == 0.1 and delay == 0")
        scores = one(forecast, filter_ + " and target == '15' and delay == 0")
        for col, expected in zip(counts, hourly):
            expect(sample[col], expected, f"{site} {col}")
        jobs = ledger.query(filter_ + " and risk_target == 0.1 and delay == 0")
        ledger_counts = (len(jobs), jobs.failed.sum(), jobs.started.sum(), jobs.success.sum(), jobs.oracle.sum())
        if ledger_counts != hourly or jobs.issue.duplicated().any():
            raise ValueError(f"{site}: hourly decisions do not match the ledger")
        expect(scores.brier, brier, f"{site} Brier score", .000005)

    for site, expected in (("Desert_Rock", (15, 234, 219, 251)),
                           ("Penn_State", (25, 90, 65, 96))):
        rule = one(decisions, f"site == {site!r} and method == 'history_min_persistence' and duration == 15 and delay == 0")
        for col, ref in zip(counts[1:], expected):
            expect(rule[col], ref, f"{site} recent-minimum {col}")
    intervals = pd.read_csv(OUT / "online_day_intervals.csv")
    physical_rule = intervals.query("method == 'lightgbm' and reference == 'history_min_persistence'")
    for site, metric, bounds in (
        ("Desert_Rock", "false_start_rate_difference", (-5.55, -.54)),
        ("Penn_State", "capture_difference", (-28.28, -5.05)),
        ("Penn_State", "false_start_rate_difference", (-14.04, 5.46)),
    ):
        effect = one(physical_rule, f"site == {site!r} and metric == {metric!r}")
        for col, expected in zip(("q025", "q975"), bounds):
            expect(100 * effect[col], expected, f"{site} {metric} {col}", .005)
    print("Main paper results verified: window counts, bridge MAE, Brier scores and decision counts.")


if __name__ == "__main__":
    main()
