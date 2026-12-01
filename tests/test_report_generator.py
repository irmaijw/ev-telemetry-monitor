from io import BytesIO
import json
from zipfile import ZipFile

import pandas as pd
import pytest

from src.config import Scenario, Thresholds
from src.data_processor import energy_coverage, process_telemetry
from src.report_generator import generate_report
from src.simulator import SimulationConfig, simulate


def artifact(report, suffix):
    return next(content for name, content in report.artifacts.items() if name.endswith(suffix))


def test_normal_report_and_archive():
    run = simulate(SimulationConfig(seed=7, sampling_interval_s=0.25))
    report = generate_report(run)
    summary = json.loads(artifact(report, "summary.json"))
    assert summary == report.summary
    assert summary["session_id"] == run.session_id
    assert summary["status"] == "PASS"
    assert summary["data_source"] == "synthetic"
    assert summary["configuration"]["seed"] == 7
    assert summary["test_duration_s"] == 249.75
    assert summary["energy"]["coverage_pct"] == 100
    assert summary["data_quality"]["completeness_pct"] == 100
    assert summary["statistics"]["aux_power_w"]["unit"] == "W"
    assert len(report.artifacts) == 5
    with ZipFile(BytesIO(report.archive)) as archive:
        assert set(archive.namelist()) == set(report.artifacts)
        for name, content in report.artifacts.items():
            assert archive.read(name) == content
            assert name.startswith(f"{run.session_id}-{summary['execution_id']}-")
    faults = pd.read_csv(BytesIO(artifact(report, "fault_events.csv")))
    assert faults.empty
    assert {"fault_code", "abnormal_sample_count", "execution_id"} <= set(faults.columns)
    markdown = artifact(report, "report.md").decode()
    for content in ("**PASS**", "**synthetic**", run.session_id, summary["execution_id"], "single-sample"):
        assert content in markdown


def test_overvoltage_report_links_independent_artifacts():
    run = simulate(SimulationConfig(Scenario.OVERVOLTAGE))
    report = generate_report(run, Thresholds(overvoltage_v=29))
    rerun = generate_report(run)
    assert report.summary["session_id"] == rerun.summary["session_id"]
    assert report.summary["execution_id"] != rerun.summary["execution_id"]
    assert report.summary["status"] == "FAIL"
    event, = report.summary["fault_events"]
    truth, = run.ground_truth
    assert event["fault_code"] == truth.fault_code == "AUX_OV"
    assert event["start_timestamp"] == truth.start_timestamp.isoformat()
    assert event["end_timestamp"] == truth.end_timestamp.isoformat()
    assert event["threshold"] == 29
    assert event["abnormal_sample_count"] == 150
    assert event["duration_s"] == 149
    for suffix, count in (("raw_telemetry.csv", 1000), ("processed_telemetry.csv", 1000), ("fault_events.csv", 1)):
        frame = pd.read_csv(BytesIO(artifact(report, suffix)))
        assert len(frame) == count
        assert frame["session_id"].unique().tolist() == [run.session_id]
        assert frame["report_session_id"].unique().tolist() == [run.session_id]
        assert frame["execution_id"].unique().tolist() == [report.summary["execution_id"]]
    assert "**FAIL**" in artifact(report, "report.md").decode()


def test_dropout_report_distinguishes_values_and_time_coverage():
    report = generate_report(simulate(SimulationConfig(Scenario.DROPOUT)))
    summary = report.summary
    assert summary["status"] == "FAIL"
    assert summary["data_quality"]["issues"][0]["row_count"] == 70
    assert summary["data_quality"]["completeness_pct"] == pytest.approx(98.25)
    assert summary["energy"]["valid_integration_s"] == pytest.approx(928)
    assert summary["energy"]["coverage_pct"] == pytest.approx(928 / 999 * 100)
    assert 0 < summary["energy"]["observed_wh"]
    frame = pd.read_csv(BytesIO(artifact(report, "processed_telemetry.csv")))
    assert frame["aux_power_w"].isna().sum() == 70
    assert frame["aux_energy_wh"].isna().sum() == 71
    assert "total session energy unknown" in artifact(report, "report.md").decode()
    assert summary["fault_events"][0]["measured_value"] is None


def test_energy_is_unavailable_if_no_interval_has_two_valid_endpoints():
    run = simulate()
    run.raw.loc[1:, "aux_voltage_v"] = float("nan")
    coverage = energy_coverage(process_telemetry(run.raw))
    assert coverage.observed_wh is None
    assert coverage.valid_integration_s == 0
    assert coverage.coverage_pct == 0


@pytest.mark.parametrize("issue", ["schema", "timestamps", "empty"])
def test_validation_failure_packages_a_failed_report(issue):
    run = simulate()
    if issue == "schema":
        run.raw = run.raw.drop(columns="aux_current_a")
    elif issue == "timestamps":
        run.raw.loc[1, "timestamp"] = run.raw.loc[0, "timestamp"]
    else:
        run.raw = run.raw.iloc[:0]
    report = generate_report(run)
    summary = json.loads(artifact(report, "summary.json"))
    assert summary["status"] == "FAIL"
    assert summary["fault_events"] == []
    assert summary["data_quality"]["issues"]
    assert summary["energy"]["coverage_pct"] is None
    assert summary["energy"]["observed_wh"] is None
    assert "Event detection unavailable." in artifact(report, "report.md").decode()


def test_coverage_uses_irregular_elapsed_time():
    run = simulate()
    run.raw = run.raw.iloc[:4].copy()
    run.raw["timestamp"] = run.raw["timestamp"].iat[0] + pd.to_timedelta([0, 2, 3, 20], unit="s")
    run.raw.loc[0, "aux_voltage_v"] = float("nan")
    coverage = energy_coverage(process_telemetry(run.raw))
    assert coverage.elapsed_s == 20
    assert coverage.valid_integration_s == 18
    assert coverage.coverage_pct == 90
