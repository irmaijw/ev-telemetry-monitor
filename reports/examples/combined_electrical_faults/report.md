# EV Telemetry Engineering Test Report

- Session ID `SYN-680e7d072522268fd831`
- Execution ID `82e45f4f34fb4d3faae2fd98a0deea3f`
- Scenario **Combined electrical faults**
- Data source **synthetic**
- Random seed 42
- Requested sampling interval 1 s
- Effective sampling interval 1 s
- Configured samples 1000
- Received samples 1000
- Test duration 999.000 s
- Result **FAIL**

Telemetry violated one or more configured fault rules.

## Illustrative thresholds

- Undervoltage below 21 V
- Overvoltage above 28 V
- Overcurrent above 20 A
- Overheating above 60 °C
- Dropout when any required sensor reading is missing

## Measurements

| Measurement | Unit | Valid samples | Min | Mean | Max | Sample SD |
|---|---|---:|---:|---:|---:|---:|
| Auxiliary voltage | V | 1000 | 19.500 | 23.476 | 24.697 | 1.685 |
| Auxiliary current | A | 1000 | 6.562 | 13.072 | 24.000 | 5.910 |
| Component temperature | °C | 1000 | 26.850 | 43.186 | 68.000 | 13.684 |
| Vehicle speed | km/h | 1000 | 0.042 | 32.994 | 65.989 | 22.989 |
| Auxiliary electrical power | W | 1000 | 128.697 | 306.378 | 590.678 | 137.323 |

- Observed auxiliary energy 85.059 Wh
- Valid integration time 999.000 s
- Energy time coverage 100.000%

Observed energy integrates adjacent valid power readings. Missing intervals are excluded, so partial coverage leaves total session energy unknown.

## Data quality

- Valid sensor readings 4000 of 4000
- Completeness 100.000%
- No validation findings.

## Detected faults

Duration is last minus first abnormal sample time. A single-sample event is 0 s.

- **AUX_UV** — Auxiliary undervoltage (high). Sensors aux_voltage_v. UTC interval 2025-01-01T00:03:20+00:00 to 2025-01-01T00:05:49+00:00. Duration 149 s across 150 abnormal samples. Worst value 19.500 V. Threshold 21.000 V.
- **AUX_OC** — Auxiliary overcurrent (high). Sensors aux_current_a. UTC interval 2025-01-01T00:05:00+00:00 to 2025-01-01T00:08:19+00:00. Duration 199 s across 200 abnormal samples. Worst value 24.000 A. Threshold 20.000 A.
- **COMP_OT** — Component overheating (high). Sensors component_temp_c. UTC interval 2025-01-01T00:06:40+00:00 to 2025-01-01T00:09:59+00:00. Duration 199 s across 200 abnormal samples. Worst value 68.000 °C. Threshold 60.000 °C.

## Limitations

Synthetic electric bus telemetry for a simplified nominal 24 V auxiliary system. No physical vehicle measurements were taken. Thresholds and severity levels are illustrative engineering assumptions and have no validation against ITRI specifications or safety standards.
