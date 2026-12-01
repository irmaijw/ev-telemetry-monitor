"""Regenerate portfolio evidence with python -m validate."""

from pathlib import Path

import numpy as np
import pandas as pd

from src.config import Scenario, Thresholds
from src.data_processor import export_csv
from src.report_generator import generate_report
from src.simulator import SimulationConfig, simulate


REPORTS = Path(__file__).resolve().parent / "reports"
EXAMPLES = {Scenario.NORMAL, Scenario.OVERVOLTAGE, Scenario.DROPOUT, Scenario.COMBINED}
EXAMPLE_FILES = {"processed_telemetry.csv", "fault_events.csv", "summary.json", "report.md"}


def validate_run(scenario, limits):
    config = SimulationConfig(scenario)
    run = simulate(config)
    report = generate_report(run, limits)
    summary = report.summary
    timestamps = run.raw["timestamp"]
    expected = [
        (item.fault_code, [item.column], item.session_id, item.start_timestamp.isoformat(),
         item.end_timestamp.isoformat(),
         int(timestamps.between(item.start_timestamp, item.end_timestamp).sum()))
        for item in run.ground_truth
    ]
    detected = [
        (event["fault_code"], event["sensor_columns"], event["session_id"], event["start_timestamp"],
         event["end_timestamp"], event["abnormal_sample_count"])
        for event in summary["fault_events"]
    ]
    expected_status = "PASS" if scenario == Scenario.NORMAL else "FAIL"

    # Independent numerical check from the synthetic input samples and timestamps.
    voltage, current = run.raw["aux_voltage_v"].to_numpy(), run.raw["aux_current_a"].to_numpy()
    power = voltage * current
    seconds = np.diff(timestamps.array.asi8) / 1e9
    usable = np.isfinite(power[:-1]) & np.isfinite(power[1:])
    interval_wh = (power[:-1] + power[1:]) * seconds / 7200
    integrated_wh = interval_wh[usable].sum()
    coverage = 100 * seconds[usable].sum() / seconds.sum()
    np.testing.assert_allclose(report.processed.data["aux_power_w"], power, equal_nan=True)
    np.testing.assert_allclose(summary["energy"]["observed_wh"], integrated_wh)
    np.testing.assert_allclose(summary["energy"]["coverage_pct"], coverage)
    pd.testing.assert_frame_equal(run.raw, simulate(config).raw)

    result = {
        "scenario": scenario.value,
        "sample_count": summary["sample_count"],
        "expected_fault_codes": ", ".join(event[0] for event in expected),
        "detected_fault_codes": ", ".join(event[0] for event in detected),
        "expected_status": expected_status,
        "actual_status": summary["status"],
        "data_completeness_pct": round(summary["data_quality"]["completeness_pct"], 6),
        "energy_coverage_pct": round(summary["energy"]["coverage_pct"], 6),
        "ground_truth_agreement": expected == detected,
    }
    return result, report


def main():
    REPORTS.mkdir(exist_ok=True)
    limits = Thresholds()
    results = []
    for scenario in Scenario:
        result, report = validate_run(scenario, limits)
        results.append(result)
        if scenario in EXAMPLES:
            folder = REPORTS / "examples" / scenario.value
            folder.mkdir(parents=True, exist_ok=True)
            for filename, content in report.artifacts.items():
                basename = filename.rsplit("-", 1)[-1]
                if basename in EXAMPLE_FILES:
                    (folder / basename).write_bytes(content)

    export_csv(pd.DataFrame(results), REPORTS / "validation_summary.csv")
    successful = sum(
        row["ground_truth_agreement"] and row["expected_status"] == row["actual_status"] for row in results
    )
    lines = [
        "# Engineering validation report", "",
        "## Objective", "",
        "Verify the synthetic 24 V auxiliary telemetry pipeline against controlled fault injections.",
        "", "## Configuration and method", "",
        "Each scenario used seed 42, 1,000 samples, a 1 s sampling interval, and a 999 s observed span.",
        "Default limits were below 21 V, above 28 V, above 20 A, and above 60 °C. "
        "Any missing required sensor reading triggered dropout.",
        "Detection used processed readings independently of injection metadata. Agreement checks compared "
        "codes, affected sensors, session IDs, first and last abnormal timestamps, and abnormal sample counts.",
        "Each raw frame was reproduced from the same configuration. Independent numerical checks compared "
        "reported power, observed trapezoidal energy, and time coverage with calculations from raw samples.",
        "", "## Results", "",
        "| Scenario | Samples | Expected codes | Detected codes | Expected | Actual | Completeness | Energy coverage | Ground truth |",
        "|---|---:|---|---|---|---|---:|---:|---|",
    ]
    for row in results:
        lines.append(
            f"| {row['scenario'].replace('_', ' ')} | {row['sample_count']} | "
            f"{row['expected_fault_codes'] or 'None'} | {row['detected_fault_codes'] or 'None'} | "
            f"{row['expected_status']} | {row['actual_status']} | {row['data_completeness_pct']:.2f}% | "
            f"{row['energy_coverage_pct']:.2f}% | {'Match' if row['ground_truth_agreement'] else 'Mismatch'} |"
        )
    dropout = next(row for row in results if row["scenario"] == Scenario.DROPOUT)
    lines += [
        "", "See [validation_summary.csv](validation_summary.csv) for machine-readable results.",
        "", "## Energy and data quality", "",
        "The power and energy numerical comparisons completed for every scenario. The dropout case had "
        f"{dropout['data_completeness_pct']:.2f}% valid sensor readings and "
        f"{dropout['energy_coverage_pct']:.2f}% energy time coverage. Completeness counts individual sensor "
        "cells. Energy time coverage requires valid voltage and current at both ends of each interval.",
        "", "## Limitations", "",
        "The model uses synthetic signals and illustrative thresholds. Results cover the defined scenarios "
        "and configurations. Hardware behavior, measurement accuracy, and safety compliance were outside the validation scope.",
        "", "## Conclusion", "",
        f"{successful} of {len(results)} scenarios matched the injected ground truth and the expected session status.",
    ]
    (REPORTS / "validation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{successful}/{len(results)} scenarios matched ground truth and expected status.")
    if successful != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
