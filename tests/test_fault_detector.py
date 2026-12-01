import numpy as np
import pytest

from src.config import Scenario, Thresholds
from src.data_processor import process_telemetry
from src.fault_detector import detect_faults, test_status as session_status
from src.simulator import SimulationConfig, simulate


@pytest.mark.parametrize(("scenario", "codes"), [
    (Scenario.NORMAL, []),
    (Scenario.UNDERVOLTAGE, ["AUX_UV"]),
    (Scenario.OVERVOLTAGE, ["AUX_OV"]),
    (Scenario.OVERCURRENT, ["AUX_OC"]),
    (Scenario.OVERHEATING, ["COMP_OT"]),
    (Scenario.DROPOUT, ["SENSOR_DROPOUT"]),
    (Scenario.COMBINED, ["AUX_UV", "AUX_OC", "COMP_OT"]),
])
def test_scenario_matches_ground_truth(scenario, codes):
    run = simulate(SimulationConfig(scenario, sampling_interval_s=0.25))
    processed = process_telemetry(run.raw)
    events = detect_faults(processed)
    assert [event.fault_code for event in events] == codes
    assert [(e.fault_code, e.sensor_columns, e.session_id, e.start_timestamp, e.end_timestamp) for e in events] == [
        (truth.fault_code, (truth.column,), truth.session_id, truth.start_timestamp, truth.end_timestamp)
        for truth in run.ground_truth
    ]
    assert session_status(processed, events) == ("FAIL" if codes else "PASS")


def test_strict_thresholds_and_event_consolidation():
    raw = simulate().raw.iloc[:6].copy()
    raw["aux_voltage_v"] = [21., 28., 29., 31., 28., 29.]
    raw["aux_current_a"] = 20.0
    raw["component_temp_c"] = 60.0
    events = detect_faults(process_telemetry(raw))
    assert [event.fault_code for event in events] == ["AUX_OV", "AUX_OV"]
    assert [event.duration_s for event in events] == [1.0, 0.0]
    assert [event.abnormal_sample_count for event in events] == [2, 1]
    assert [event.measured_value for event in events] == [31.0, 29.0]
    assert events[0].threshold == 28.0
    assert events[0].start_timestamp == raw.at[2, "timestamp"]
    assert events[0].end_timestamp == raw.at[3, "timestamp"]
    assert detect_faults(process_telemetry(raw), Thresholds(overvoltage_v=32.0)) == ()


def test_dropout_collects_affected_sensors_and_splits_on_recovery():
    raw = simulate().raw.iloc[:5].copy()
    raw.loc[[0, 3], "aux_current_a"] = np.nan
    raw.loc[1, "component_temp_c"] = np.nan
    events = detect_faults(process_telemetry(raw))
    assert [event.fault_code for event in events] == ["SENSOR_DROPOUT", "SENSOR_DROPOUT"]
    assert events[0].sensor_columns == ("aux_current_a", "component_temp_c")
    assert events[0].severity == "critical"
    assert events[0].threshold is None
    assert events[0].measured_value is None
    assert events[0].duration_s == 1
    assert events[0].abnormal_sample_count == 2
    assert events[1].start_timestamp == raw.at[3, "timestamp"]


@pytest.mark.parametrize("issue", ["invalid_sensor", "duplicate_timestamp", "mixed_session", "empty_session"])
def test_critical_quality_issue_fails_without_a_fault_event(issue):
    raw = simulate().raw.iloc[:3].copy()
    if issue == "invalid_sensor":
        raw.loc[0, "aux_voltage_v"] = -1
    elif issue == "duplicate_timestamp":
        raw.loc[1, "timestamp"] = raw.loc[0, "timestamp"]
    elif issue == "mixed_session":
        raw.loc[1, "session_id"] = "other"
    else:
        raw = raw.iloc[:0]
    processed = process_telemetry(raw)
    events = detect_faults(processed)
    assert events == ()
    assert session_status(processed, events) == "FAIL"
