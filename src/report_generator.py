"""Analyze a synthetic run and export a traceable, in-memory report package."""

from dataclasses import asdict, dataclass, fields
from io import BytesIO
import json
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd

from .config import SENSOR_LIMITS, TELEMETRY_COLUMNS, Thresholds
from .data_processor import (
    ProcessedTelemetry, QualityIssue, energy_coverage, export_csv,
    process_telemetry, summary_statistics,
)
from .fault_detector import FaultEvent, detect_faults, test_status
from .simulator import SimulationResult


MEASUREMENTS = {
    "aux_voltage_v": ("Auxiliary voltage", "V"),
    "aux_current_a": ("Auxiliary current", "A"),
    "component_temp_c": ("Component temperature", "°C"),
    "vehicle_speed_kmh": ("Vehicle speed", "km/h"),
    "aux_power_w": ("Auxiliary electrical power", "W"),
    "aux_energy_wh": ("Observed cumulative energy", "Wh"),
}
FAULT_DURATION = "Duration is last minus first abnormal sample time. A single-sample event is 0 s."
ENERGY_METHOD = (
    "Observed energy integrates adjacent valid power readings. Missing intervals are excluded, "
    "so partial coverage leaves total session energy unknown."
)
LIMITATIONS = (
    "Synthetic electric bus telemetry for a simplified nominal 24 V auxiliary system. "
    "No physical vehicle measurements were taken. Thresholds and severity levels are illustrative "
    "engineering assumptions and have no validation against ITRI specifications or safety standards."
)


@dataclass
class TestReport:
    processed: ProcessedTelemetry
    events: pd.DataFrame
    summary: dict
    artifacts: dict[str, bytes]
    archive: bytes


def generate_report(run: SimulationResult, thresholds: Thresholds = Thresholds()) -> TestReport:
    """Run validation and detection once so every artifact uses the same verdict."""
    execution_id = uuid4().hex
    validation_error = None
    try:
        processed = process_telemetry(run.raw)
    except ValueError as exc:
        validation_error = str(exc)
        processed = process_telemetry(pd.DataFrame(columns=TELEMETRY_COLUMNS))
        processed.issues = (QualityIssue("INVALID_SCHEMA", "schema", ()),)

    events = detect_faults(processed, thresholds)
    records = []
    for event in events:
        record = asdict(event)
        record["start_timestamp"] = event.start_timestamp.isoformat()
        record["end_timestamp"] = event.end_timestamp.isoformat()
        record["sensor_columns"] = list(event.sensor_columns)
        records.append(record)

    valid = processed.data[list(SENSOR_LIMITS)].notna()
    expected_cells = len(run.raw) * len(SENSOR_LIMITS)
    valid_count = int(valid.sum().sum())
    issues = [
        {"code": issue.code, "column": issue.column, "row_count": len(issue.rows),
         "rows": [int(row) for row in issue.rows]}
        for issue in processed.issues
    ]
    stats = summary_statistics(processed)
    energy = energy_coverage(processed)
    status = test_status(processed, events)
    if not processed.timeline_usable:
        interpretation = "Validation could not establish a usable session timeline. Event timing and energy coverage are unavailable."
    elif issues and events:
        interpretation = "Detected faults and critical data-quality findings require investigation."
    elif issues:
        interpretation = "Critical data-quality findings prevent a passing result."
    elif events:
        interpretation = "Telemetry violated one or more configured fault rules."
    else:
        interpretation = "Telemetry met the configured rules and passed data-quality checks."

    interval_ns = round(run.config.sampling_interval_s * 1e9)
    summary = {
        "session_id": run.session_id,
        "execution_id": execution_id,
        "scenario": run.config.scenario.value,
        "configuration": asdict(run.config),
        "sampling_interval_s": interval_ns / 1e9,
        "sample_count": len(run.raw),
        "test_duration_s": energy.elapsed_s,
        "data_source": "synthetic",
        "thresholds": asdict(thresholds),
        "statistics": {
            column: {"unit": unit, **{
                name: float(value) if pd.notna(value) else None
                for name, value in stats.loc[column].items()
            }}
            for column, (_, unit) in MEASUREMENTS.items() if column != "aux_energy_wh"
        },
        "energy": asdict(energy),
        "data_quality": {
            "timeline_usable": processed.timeline_usable,
            "completeness_pct": 100 * valid_count / expected_cells if expected_cells else None,
            "valid_sensor_readings": valid_count,
            "expected_sensor_readings": expected_cells,
            "validation_error": validation_error,
            "issues": issues,
        },
        "fault_events": records,
        "status": status,
        "interpretation": interpretation,
        "fault_duration_convention": FAULT_DURATION,
        "energy_method": ENERGY_METHOD,
        "limitations": LIMITATIONS,
    }

    fault_table = pd.DataFrame(records, columns=[field.name for field in fields(FaultEvent)])
    fault_table["sensor_columns"] = fault_table["sensor_columns"].map(", ".join)
    prefix = f"{run.session_id}-{execution_id}"
    # The bundle session ID stays available even when source rows have invalid IDs.
    artifacts = {}
    for name, frame in (
        ("raw_telemetry.csv", run.raw),
        ("processed_telemetry.csv", processed.data),
        ("fault_events.csv", fault_table),
    ):
        traced = frame.assign(report_session_id=run.session_id, execution_id=execution_id)
        artifacts[f"{prefix}-{name}"] = export_csv(traced).encode("utf-8")

    artifacts[f"{prefix}-summary.json"] = json.dumps(
        summary, indent=2, ensure_ascii=False, allow_nan=False
    ).encode("utf-8")
    artifacts[f"{prefix}-report.md"] = _markdown(summary).encode("utf-8")
    buffer = BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED) as archive:
        for name, content in artifacts.items():
            archive.writestr(name, content)
    return TestReport(processed, fault_table, summary, artifacts, buffer.getvalue())


def _value(value, digits=3):
    return "N/A" if value is None else f"{value:.{digits}f}"


def _markdown(summary):
    quality = summary["data_quality"]
    energy = summary["energy"]
    limits = summary["thresholds"]
    configuration = summary["configuration"]
    lines = [
        "# EV Telemetry Engineering Test Report", "",
        f"- Session ID `{summary['session_id']}`",
        f"- Execution ID `{summary['execution_id']}`",
        f"- Scenario **{summary['scenario'].replace('_', ' ').capitalize()}**",
        f"- Data source **{summary['data_source']}**",
        f"- Random seed {configuration['seed']}",
        f"- Requested sampling interval {configuration['sampling_interval_s']:g} s",
        f"- Effective sampling interval {summary['sampling_interval_s']:g} s",
        f"- Configured samples {configuration['sample_count']}",
        f"- Received samples {summary['sample_count']}",
        f"- Test duration {_value(summary['test_duration_s'])} s",
        f"- Result **{summary['status']}**", "", summary["interpretation"], "",
        "## Illustrative thresholds", "",
        f"- Undervoltage below {limits['undervoltage_v']:g} V",
        f"- Overvoltage above {limits['overvoltage_v']:g} V",
        f"- Overcurrent above {limits['overcurrent_a']:g} A",
        f"- Overheating above {limits['overheating_c']:g} °C",
        "- Dropout when any required sensor reading is missing", "",
        "## Measurements", "",
        "| Measurement | Unit | Valid samples | Min | Mean | Max | Sample SD |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for column, stats in summary["statistics"].items():
        name, unit = MEASUREMENTS[column]
        values = " | ".join(_value(stats[key]) for key in ("min", "mean", "max", "std"))
        lines.append(f"| {name} | {unit} | {int(stats['count'])} | {values} |")
    lines.extend([
        "", f"- Observed auxiliary energy {_value(energy['observed_wh'])} Wh",
        f"- Valid integration time {_value(energy['valid_integration_s'])} s",
        f"- Energy time coverage {_value(energy['coverage_pct'])}%",
        "", ENERGY_METHOD, "", "## Data quality", "",
        f"- Valid sensor readings {quality['valid_sensor_readings']} of {quality['expected_sensor_readings']}",
        f"- Completeness {_value(quality['completeness_pct'])}%",
    ])
    if quality["validation_error"]:
        lines.append(f"- Validation error — {quality['validation_error']}")
    for issue in quality["issues"]:
        lines.append(f"- {issue['code']} on {issue['column']} ({issue['row_count']} flagged rows)")
    if not quality["issues"]:
        lines.append("- No validation findings.")

    lines.extend(["", "## Detected faults", "", FAULT_DURATION, ""])
    for event in summary["fault_events"]:
        sensors = ", ".join(event["sensor_columns"])
        unit = MEASUREMENTS[event["sensor_columns"][0]][1] if event["threshold"] is not None else ""
        lines.append(
            f"- **{event['fault_code']}** — {event['fault_type']} ({event['severity']}). "
            f"Sensors {sensors}. UTC interval {event['start_timestamp']} to {event['end_timestamp']}. "
            f"Duration {event['duration_s']:g} s across {event['abnormal_sample_count']} abnormal samples. "
            f"Worst value {_value(event['measured_value'])} {unit}. Threshold {_value(event['threshold'])} {unit}."
        )
    if not summary["fault_events"]:
        lines.append("No events detected." if quality["timeline_usable"] else "Event detection unavailable.")
    lines.extend(["", "## Limitations", "", LIMITATIONS, ""])
    return "\n".join(lines)
