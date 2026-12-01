from io import StringIO
from pathlib import Path
from uuid import uuid4

import numpy as np
import pandas as pd
import pytest

from src.data_processor import export_csv, process_telemetry, summary_statistics
from src.simulator import simulate


@pytest.fixture
def raw():
    data = simulate().raw.iloc[:5].copy()
    data["timestamp"] = data["timestamp"].iloc[0] + pd.to_timedelta([0, 2, 5, 9, 14], unit="s")
    data["aux_voltage_v"] = 24.0
    data["aux_current_a"] = [5., 10., 15., 20., 25.]
    return data


def test_recomputes_power_and_integrates_irregular_intervals(raw):
    processed = process_telemetry(raw)
    assert processed.issues == ()
    np.testing.assert_allclose(processed.data["aux_power_w"], [120, 240, 360, 480, 600])
    np.testing.assert_allclose(processed.data["aux_energy_wh"], np.array([0, 360, 1260, 2940, 5640]) / 3600)
    assert summary_statistics(processed).loc["aux_power_w", "mean"] == 360


def test_missing_measurements_leave_gaps_in_power_and_energy(raw):
    raw.loc[2, "aux_voltage_v"] = np.nan
    processed = process_telemetry(raw)
    assert [(issue.code, issue.rows) for issue in processed.issues] == [("MISSING_SENSOR", (2,))]
    assert processed.missing_sensors.at[2, "aux_voltage_v"]
    assert np.isnan(processed.data.at[2, "aux_power_w"])
    np.testing.assert_allclose(
        processed.data["aux_energy_wh"], [0, 0.1, np.nan, np.nan, 3060 / 3600], equal_nan=True
    )


def test_bad_values_and_timestamps_are_reported(raw):
    raw.loc[1, "timestamp"] = raw.loc[0, "timestamp"]
    raw.loc[3, "timestamp"] = raw.loc[0, "timestamp"] - pd.Timedelta(seconds=1)
    raw.loc[4, "timestamp"] = pd.NaT
    raw.loc[0, "aux_current_a"] = -1
    raw.loc[1, "vehicle_speed_kmh"] = np.inf
    processed = process_telemetry(raw)
    findings = {(issue.code, issue.column): issue.rows for issue in processed.issues}
    assert findings == {
        ("MISSING_TIMESTAMP", "timestamp"): (4,),
        ("DUPLICATE_TIMESTAMP", "timestamp"): (0, 1),
        ("OUT_OF_ORDER_TIMESTAMP", "timestamp"): (3,),
        ("INVALID_SENSOR", "aux_current_a"): (0,),
        ("INVALID_SENSOR", "vehicle_speed_kmh"): (1,),
    }
    assert not processed.timeline_usable
    assert processed.data["aux_energy_wh"].isna().all()
    assert processed.data["aux_power_w"].iloc[0:].isna().sum() == 1


def test_required_columns(raw):
    with pytest.raises(ValueError, match="aux_current_a"):
        process_telemetry(raw.drop(columns="aux_current_a"))


def test_csv_round_trip(raw):
    expected = process_telemetry(raw)
    path = Path(__file__).resolve().parents[1] / "data" / f"test-{uuid4().hex}.csv"
    try:
        assert export_csv(expected.data, path) is None
        csv_text = path.read_text(encoding="utf-8")
    finally:
        path.unlink(missing_ok=True)
    assert csv_text == export_csv(expected.data)
    from_csv = process_telemetry(pd.read_csv(StringIO(csv_text)))
    pd.testing.assert_frame_equal(expected.data, from_csv.data)
