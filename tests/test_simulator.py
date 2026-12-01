import pandas as pd
import pytest

from src.config import TELEMETRY_COLUMNS, Scenario
from src.simulator import SimulationConfig, simulate


def test_reproducible_run_and_identity():
    config = SimulationConfig(Scenario.COMBINED, seed=73, sample_count=1200, sampling_interval_s=0.25)
    first, second = simulate(config), simulate(config)
    pd.testing.assert_frame_equal(first.raw, second.raw)
    assert first.ground_truth == second.ground_truth
    changed = simulate(SimulationConfig(Scenario.COMBINED, seed=74))
    assert changed.session_id != first.session_id
    assert changed.raw.at[0, "aux_voltage_v"] != first.raw.at[0, "aux_voltage_v"]


def test_schema_and_timing():
    result = simulate(SimulationConfig(sampling_interval_s=0.125))
    data = result.raw
    assert tuple(data.columns) == TELEMETRY_COLUMNS
    assert len(data) == 1000
    assert data["session_id"].unique().tolist() == [result.session_id]
    assert data["data_source"].unique().tolist() == ["synthetic"]
    assert str(data["timestamp"].dt.tz) == "UTC"
    assert data["timestamp"].diff().iloc[1:].eq(pd.Timedelta(milliseconds=125)).all()
    assert result.ground_truth == ()


@pytest.mark.parametrize("kwargs", [
    {"sample_count": 999}, {"sample_count": 1000.0}, {"seed": -1},
    {"sampling_interval_s": 0}, {"sampling_interval_s": float("inf")},
    {"sampling_interval_s": 1e9}, {"scenario": "unknown"},
])
def test_invalid_configuration(kwargs):
    with pytest.raises(ValueError):
        SimulationConfig(**kwargs)
