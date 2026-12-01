"""Validate a single session and calculate auxiliary power and observed energy."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .config import DERIVED_COLUMNS, REQUIRED_COLUMNS, SENSOR_LIMITS


@dataclass(frozen=True)
class QualityIssue:
    code: str
    column: str
    rows: tuple[int, ...]


@dataclass
class ProcessedTelemetry:
    data: pd.DataFrame
    issues: tuple[QualityIssue, ...]
    missing_sensors: pd.DataFrame
    timeline_usable: bool


@dataclass(frozen=True)
class EnergyCoverage:
    observed_wh: float | None
    valid_integration_s: float | None
    elapsed_s: float | None
    coverage_pct: float | None


def energy_coverage(processed: ProcessedTelemetry) -> EnergyCoverage:
    """Measure the fraction of elapsed time bounded by valid power samples."""
    if not processed.timeline_usable:
        return EnergyCoverage(None, None, None, None)
    data = processed.data
    elapsed = data["timestamp"].diff().dt.total_seconds()
    duration = float(elapsed.sum())
    energy = data["aux_energy_wh"].dropna()
    valid_time = float(elapsed.loc[energy.index].sum())
    observed = float(energy.iloc[-1]) if valid_time > 0 else None
    return EnergyCoverage(observed, valid_time, duration, 100 * valid_time / duration if duration else None)


def electrical_metrics(data: pd.DataFrame) -> pd.DataFrame:
    """Integrate adjacent valid power samples with the trapezoidal rule.

    Energy starts at zero for a valid first reading. Unobserved intervals yield
    NaN at their endpoints (as the interval's ending row). Later valid intervals
    resume accumulating observed energy without estimating the skipped intervals.
    """
    power = data["aux_voltage_v"] * data["aux_current_a"]
    elapsed_hours = data["timestamp"].diff().dt.total_seconds() / 3600
    increments = (power.shift() + power) / 2 * elapsed_hours
    increments = increments.where(elapsed_hours > 0)
    if not increments.empty and pd.notna(power.iloc[0]):
        increments.iloc[0] = 0.0
    return pd.DataFrame({"aux_power_w": power, "aux_energy_wh": increments.cumsum()})


def process_telemetry(raw: pd.DataFrame) -> ProcessedTelemetry:
    """Return quality findings with zero-based input row positions.

    A missing schema raises ValueError. All row-level findings are critical.
    An ambiguous timeline or session identity prevents event timing and energy
    integration. Naive timestamps are interpreted as UTC.
    """
    if not raw.columns.is_unique:
        raise ValueError("Telemetry column labels must be unique")
    absent = set(REQUIRED_COLUMNS).difference(raw.columns)
    if absent:
        raise ValueError(f"Missing required columns: {', '.join(sorted(absent))}")

    data = raw.copy().reset_index(drop=True)
    issues = []

    def record(code, column, mask):
        if mask.any():
            issues.append(QualityIssue(code, column, tuple(mask.index[mask])))

    if data.empty:
        issues.append(QualityIssue("EMPTY_SESSION", "session_id", ()))
    session_ids = data["session_id"]
    invalid_id = ~session_ids.map(lambda value: isinstance(value, str) and bool(value.strip())).astype(bool)
    record("INVALID_SESSION_ID", "session_id", invalid_id)
    mixed_session = session_ids[~invalid_id].nunique() > 1
    if mixed_session:
        issues.append(QualityIssue("MIXED_SESSION_IDS", "session_id", tuple(data.index)))

    raw_timestamp = data["timestamp"]
    timestamps = pd.to_datetime(raw_timestamp, utc=True, errors="coerce", format="mixed")
    record("MISSING_TIMESTAMP", "timestamp", raw_timestamp.isna())
    record("INVALID_TIMESTAMP", "timestamp", raw_timestamp.notna() & timestamps.isna())
    duplicates = timestamps.notna() & timestamps.duplicated(keep=False)
    unordered = timestamps.diff() < pd.Timedelta(0)
    record("DUPLICATE_TIMESTAMP", "timestamp", duplicates)
    record("OUT_OF_ORDER_TIMESTAMP", "timestamp", unordered)
    data["timestamp"] = timestamps

    missing_sensors = data[list(SENSOR_LIMITS)].isna()
    for column, (low, high) in SENSOR_LIMITS.items():
        values = pd.to_numeric(data[column], errors="coerce")
        missing = missing_sensors[column]
        valid = values.between(low, high).fillna(False)
        record("MISSING_SENSOR", column, missing)
        record("INVALID_SENSOR", column, ~missing & ~valid)
        data[column] = values.where(valid).astype(float)

    timeline_usable = not (
        data.empty or invalid_id.any() or mixed_session or timestamps.isna().any()
        or duplicates.any() or unordered.any()
    )
    data[list(DERIVED_COLUMNS)] = electrical_metrics(data)
    if not timeline_usable:
        data["aux_energy_wh"] = float("nan")
    return ProcessedTelemetry(data, tuple(issues), missing_sensors, timeline_usable)


def summary_statistics(processed: ProcessedTelemetry) -> pd.DataFrame:
    """Return count, mean, sample SD, quartiles and range in native column units."""
    return processed.data[[*SENSOR_LIMITS, *DERIVED_COLUMNS]].describe().T


def export_csv(data: pd.DataFrame, path: str | Path | None = None) -> str | None:
    """Return CSV text or write to a caller-selected path."""
    return data.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")
