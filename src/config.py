"""Shared schema and illustrative engineering assumptions."""

from dataclasses import dataclass
from enum import StrEnum
from math import isfinite


class Scenario(StrEnum):
    NORMAL = "normal"
    UNDERVOLTAGE = "auxiliary_undervoltage"
    OVERVOLTAGE = "auxiliary_overvoltage"
    OVERCURRENT = "auxiliary_overcurrent"
    OVERHEATING = "component_overheating"
    DROPOUT = "sensor_dropout"
    COMBINED = "combined_electrical_faults"


SENSOR_LIMITS = {
    "aux_voltage_v": (0, 60),
    "aux_current_a": (0, 100),
    "component_temp_c": (-40, 150),
    "vehicle_speed_kmh": (0, 120),
}
REQUIRED_COLUMNS = ("timestamp", "session_id", *SENSOR_LIMITS)
DERIVED_COLUMNS = ("aux_power_w", "aux_energy_wh")
TELEMETRY_COLUMNS = (*REQUIRED_COLUMNS, *DERIVED_COLUMNS, "data_source")


@dataclass(frozen=True)
class Thresholds:
    """Strict comparisons against illustrative limits for a nominal 24 V system."""

    undervoltage_v: float = 21.0
    overvoltage_v: float = 28.0
    overcurrent_a: float = 20.0
    overheating_c: float = 60.0

    def __post_init__(self):
        for column, threshold in (
            ("aux_voltage_v", self.undervoltage_v),
            ("aux_voltage_v", self.overvoltage_v),
            ("aux_current_a", self.overcurrent_a),
            ("component_temp_c", self.overheating_c),
        ):
            low, high = SENSOR_LIMITS[column]
            if not isfinite(threshold) or not low < threshold < high:
                raise ValueError(f"Threshold for {column} must be within ({low}, {high})")
        if self.undervoltage_v >= self.overvoltage_v:
            raise ValueError("Undervoltage threshold must be below overvoltage threshold")
