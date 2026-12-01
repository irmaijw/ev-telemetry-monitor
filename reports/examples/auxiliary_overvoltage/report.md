# EV Telemetry Engineering Test Report

- Session ID `SYN-53ea67b376d15a4de3fe`
- Execution ID `4c2199cc6846457ca4eb3adbd29b2128`
- Scenario **Auxiliary overvoltage**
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
| Auxiliary voltage | V | 1000 | 23.711 | 25.126 | 30.500 | 2.269 |
| Auxiliary current | A | 1000 | 6.562 | 10.508 | 14.481 | 2.496 |
| Component temperature | °C | 1000 | 26.850 | 36.986 | 47.248 | 5.783 |
| Vehicle speed | km/h | 1000 | 0.042 | 32.994 | 65.989 | 22.989 |
| Auxiliary electrical power | W | 1000 | 161.490 | 262.215 | 410.912 | 58.676 |

- Observed auxiliary energy 72.791 Wh
- Valid integration time 999.000 s
- Energy time coverage 100.000%

Observed energy integrates adjacent valid power readings. Missing intervals are excluded, so partial coverage leaves total session energy unknown.

## Data quality

- Valid sensor readings 4000 of 4000
- Completeness 100.000%
- No validation findings.

## Detected faults

Duration is last minus first abnormal sample time. A single-sample event is 0 s.

- **AUX_OV** — Auxiliary overvoltage (high). Sensors aux_voltage_v. UTC interval 2025-01-01T00:03:20+00:00 to 2025-01-01T00:05:49+00:00. Duration 149 s across 150 abnormal samples. Worst value 30.500 V. Threshold 28.000 V.

## Limitations

Synthetic electric bus telemetry for a simplified nominal 24 V auxiliary system. No physical vehicle measurements were taken. Thresholds and severity levels are illustrative engineering assumptions and have no validation against ITRI specifications or safety standards.
