"""Detect rule violations from validated telemetry without injection metadata."""

from dataclasses import dataclass
from operator import gt, lt

import numpy as np
import pandas as pd

from .config import Thresholds
from .data_processor import ProcessedTelemetry


@dataclass(frozen=True)
class FaultEvent:
    fault_code: str
    fault_type: str
    severity: str
    start_timestamp: pd.Timestamp
    end_timestamp: pd.Timestamp
    duration_s: float
    measured_value: float | None
    threshold: float | None
    session_id: str
    sensor_columns: tuple[str, ...]
    abnormal_sample_count: int


def detect_faults(
    processed: ProcessedTelemetry, thresholds: Thresholds = Thresholds()
) -> tuple[FaultEvent, ...]:
    """Use strict comparisons and group consecutive abnormal rows per rule.

    Start and end are observed sample times, so single-sample duration is zero.
    The measured value is the worst valid reading in the event. Dropout has no
    numeric value or limit and lists the sensors missing anywhere in the event.
    """
    if not processed.timeline_usable:
        return ()

    data = processed.data
    timestamps = data["timestamp"]
    session_id = data["session_id"].iat[0]
    rules = (
        ("AUX_UV", "Auxiliary undervoltage", "high", "aux_voltage_v", lt, thresholds.undervoltage_v),
        ("AUX_OV", "Auxiliary overvoltage", "high", "aux_voltage_v", gt, thresholds.overvoltage_v),
        ("AUX_OC", "Auxiliary overcurrent", "high", "aux_current_a", gt, thresholds.overcurrent_a),
        ("COMP_OT", "Component overheating", "high", "component_temp_c", gt, thresholds.overheating_c),
    )
    events = []

    def add_event(code, fault_type, severity, first, last, measured, threshold, columns):
        start, end = timestamps.iat[first], timestamps.iat[last]
        events.append(FaultEvent(
            code, fault_type, severity, start, end, (end.value - start.value) / 1e9,
            measured, threshold, session_id, columns, int(last - first + 1),
        ))

    for code, fault_type, severity, column, compare, threshold in rules:
        values = data[column]
        for first, last in _runs(compare(values, threshold)):
            window = values.iloc[first:last + 1]
            measured = window.min() if compare is lt else window.max()
            add_event(code, fault_type, severity, first, last, float(measured), threshold, (column,))

    missing = processed.missing_sensors
    for first, last in _runs(missing.any(axis=1)):
        affected = missing.iloc[first:last + 1].any()
        add_event("SENSOR_DROPOUT", "Sensor dropout", "critical", first, last,
                  None, None, tuple(affected.index[affected]))

    return tuple(sorted(events, key=lambda event: (event.start_timestamp, event.fault_code)))


def _runs(mask: pd.Series):
    edges = np.flatnonzero(np.diff(mask.to_numpy(dtype=bool), prepend=False, append=False))
    return zip(edges[::2], edges[1::2] - 1)


def test_status(processed: ProcessedTelemetry, events: tuple[FaultEvent, ...]) -> str:
    """Return FAIL for any detected fault or critical data-quality finding."""
    return "FAIL" if processed.issues or events else "PASS"
