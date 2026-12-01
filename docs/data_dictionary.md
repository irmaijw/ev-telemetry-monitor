# Data dictionary

## Telemetry records

| Column | Type | Unit | Meaning and validity |
|---|---|---|---|
| `timestamp` | UTC datetime | — | Required, strictly increasing and unique within a session. Naive input is interpreted as UTC |
| `session_id` | String | — | Required nonempty simulation identifier. One per input frame |
| `aux_voltage_v` | Float | V | Required auxiliary rail voltage, 0–60 inclusive |
| `aux_current_a` | Float | A | Required auxiliary load current, 0–100 inclusive |
| `component_temp_c` | Float | °C | Required component temperature, −40–150 inclusive |
| `vehicle_speed_kmh` | Float | km/h | Required vehicle speed, 0–120 inclusive |
| `aux_power_w` | Float | W | Derived product of valid voltage and current |
| `aux_energy_wh` | Float | Wh | Cumulative observed trapezoidal energy, excluding intervals without valid power endpoints |
| `data_source` | String | — | Simulator emits `synthetic` |
| `report_session_id` | String | — | Report bundle session ID added to exported CSV records |
| `execution_id` | String | — | Random UUID hex identifying one report generation, added to exported CSV records |

The inclusive ranges are processor plausibility assumptions. Fault rules use narrower illustrative engineering limits. Missing source readings and invalid values are separately recorded. Rejected numeric readings become NaN in processed telemetry. CSV renders missing measurements as empty cells, JSON uses null for unavailable statistics or measurements, and the dashboard displays N/A where applicable.

The first row initializes cumulative energy to zero if its power reading is valid. An interval without two valid endpoints produces a missing energy value at the ending row. Later valid intervals continue the observed subtotal. Coverage measures valid integration time divided by elapsed time. If no interval can be integrated, the report marks observed energy unavailable.

## Fault event records

| Field | Type | Meaning |
|---|---|---|
| `fault_code` | String | AUX_UV, AUX_OV, AUX_OC, COMP_OT, or SENSOR_DROPOUT |
| `fault_type` | String | Human-readable fault description |
| `severity` | String | Illustrative classification, high for electrical/thermal rules and critical for dropout |
| `start_timestamp` | UTC datetime | First abnormal observation |
| `end_timestamp` | UTC datetime | Last abnormal observation |
| `duration_s` | Float | Timestamp difference in seconds. A single observation yields 0 |
| `measured_value` | Nullable float | Worst observation in the affected sensor's unit. Unavailable for dropout |
| `threshold` | Nullable float | Active limit in the affected sensor's unit. Unavailable for dropout |
| `session_id` | String | ID associated with the processed telemetry |
| `sensor_columns` | List of strings in JSON, comma-separated in CSV | Affected sensor columns |
| `abnormal_sample_count` | Integer | Number of consecutive abnormal rows for the rule |
| `report_session_id`, `execution_id` | Strings | Bundle provenance on exported fault CSV rows |

A dropout event counts rows with at least one missing required sensor and lists every sensor affected during its interval. The JSON quality section records finding code, affected column, flagged row count, and zero-based row positions. Sensor completeness is the percentage of valid cells across the four required sensor columns.
