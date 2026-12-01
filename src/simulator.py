"""Generate synthetic telemetry and independent injection ground truth."""

from dataclasses import dataclass
from hashlib import sha256
from math import isfinite

import numpy as np
import pandas as pd

from .config import TELEMETRY_COLUMNS, Scenario
from .data_processor import electrical_metrics


START = pd.Timestamp("2025-01-01T00:00:00Z")


@dataclass(frozen=True)
class SimulationConfig:
    scenario: Scenario = Scenario.NORMAL
    seed: int = 42
    sample_count: int = 1_000
    sampling_interval_s: float = 1.0

    def __post_init__(self):
        object.__setattr__(self, "scenario", Scenario(self.scenario))
        if isinstance(self.seed, bool) or not isinstance(self.seed, int) or self.seed < 0:
            raise ValueError("seed must be a nonnegative integer")
        if (isinstance(self.sample_count, bool) or not isinstance(self.sample_count, int)
                or self.sample_count < 1_000):
            raise ValueError("sample_count must be an integer of at least 1,000")
        interval = self.sampling_interval_s
        if not isfinite(interval) or interval < 1e-9:
            raise ValueError("sampling_interval_s must be finite and at least 1 ns")
        available_ns = pd.Timestamp.max.value - START.value
        if interval > available_ns / 1e9 or (
            (self.sample_count - 1) * round(interval * 1e9) > available_ns
        ):
            raise ValueError("Simulation duration exceeds the timestamp range")


@dataclass(frozen=True)
class InjectedFault:
    fault_code: str
    column: str
    session_id: str
    start_timestamp: pd.Timestamp
    end_timestamp: pd.Timestamp


@dataclass
class SimulationResult:
    config: SimulationConfig
    session_id: str
    raw: pd.DataFrame
    ground_truth: tuple[InjectedFault, ...]


UNDERVOLTAGE = ("AUX_UV", "aux_voltage_v", 0.20, 0.35, 19.5)
OVERVOLTAGE = ("AUX_OV", "aux_voltage_v", 0.20, 0.35, 30.5)
OVERCURRENT = ("AUX_OC", "aux_current_a", 0.30, 0.50, 24.0)
OVERHEATING = ("COMP_OT", "component_temp_c", 0.40, 0.60, 68.0)
DROPOUT = ("SENSOR_DROPOUT", "aux_voltage_v", 0.65, 0.72, np.nan)
INJECTIONS = {
    Scenario.NORMAL: (),
    Scenario.UNDERVOLTAGE: (UNDERVOLTAGE,),
    Scenario.OVERVOLTAGE: (OVERVOLTAGE,),
    Scenario.OVERCURRENT: (OVERCURRENT,),
    Scenario.OVERHEATING: (OVERHEATING,),
    Scenario.DROPOUT: (DROPOUT,),
    Scenario.COMBINED: (UNDERVOLTAGE, OVERCURRENT, OVERHEATING),
}


def simulate(config: SimulationConfig = SimulationConfig()) -> SimulationResult:
    rng = np.random.default_rng(config.seed)
    count = config.sample_count
    run_position = np.arange(count) / count
    drive_cycle = (1 - np.cos(8 * np.pi * run_position)) / 2
    interval_ns = round(config.sampling_interval_s * 1e9)
    timestamps = pd.date_range(START, periods=count, freq=pd.Timedelta(interval_ns, unit="ns"))
    identity = f"v1|{config.scenario}|{config.seed}|{count}|{interval_ns}"
    session_id = "SYN-" + sha256(identity.encode()).hexdigest()[:20]
    raw = pd.DataFrame({
        "timestamp": timestamps,
        "session_id": session_id,
        "aux_voltage_v": 24.5 - 0.6 * drive_cycle + rng.uniform(-0.2, 0.2, count),
        "aux_current_a": 7 + 7 * drive_cycle + rng.uniform(-0.5, 0.5, count),
        "component_temp_c": 27 + 20 * run_position + rng.uniform(-0.3, 0.3, count),
        "vehicle_speed_kmh": 65 * drive_cycle + rng.uniform(0, 1, count),
        "data_source": "synthetic",
    })
    ground_truth = []
    for code, column, start_fraction, stop_fraction, value in INJECTIONS[config.scenario]:
        first = int(count * start_fraction)
        stop = int(count * stop_fraction)
        raw.loc[first:stop - 1, column] = value
        ground_truth.append(InjectedFault(code, column, session_id, timestamps[first], timestamps[stop - 1]))
    raw = raw.join(electrical_metrics(raw))
    return SimulationResult(config, session_id, raw.loc[:, list(TELEMETRY_COLUMNS)], tuple(ground_truth))
