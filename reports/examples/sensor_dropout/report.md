# EV Telemetry Engineering Test Report

- Session ID `SYN-23caf56541eb04dd0120`
- Execution ID `04d7be3ccd69412c91151810a6448f57`
- Scenario **Sensor dropout**
- Data source **synthetic**
- Random seed 42
- Requested sampling interval 1 s
- Effective sampling interval 1 s
- Configured samples 1000
- Received samples 1000
- Test duration 999.000 s
- Result **FAIL**

Detected faults and critical data-quality findings require investigation.

## Illustrative thresholds

- Undervoltage below 21 V
- Overvoltage above 28 V
- Overcurrent above 20 A
- Overheating above 60 °C
- Dropout when any required sensor reading is missing

## Measurements

| Measurement | Unit | Valid samples | Min | Mean | Max | Sample SD |
|---|---|---:|---:|---:|---:|---:|
| Auxiliary voltage | V | 930 | 23.711 | 24.199 | 24.697 | 0.239 |
| Auxiliary current | A | 1000 | 6.562 | 10.508 | 14.481 | 2.496 |
| Component temperature | °C | 1000 | 26.850 | 36.986 | 47.248 | 5.783 |
| Vehicle speed | km/h | 1000 | 0.042 | 32.994 | 65.989 | 22.989 |
| Auxiliary electrical power | W | 930 | 161.490 | 253.249 | 348.756 | 59.520 |

- Observed auxiliary energy 65.306 Wh
- Valid integration time 928.000 s
- Energy time coverage 92.893%

Observed energy integrates adjacent valid power readings. Missing intervals are excluded, so partial coverage leaves total session energy unknown.

## Data quality

- Valid sensor readings 3930 of 4000
- Completeness 98.250%
- MISSING_SENSOR on aux_voltage_v (70 flagged rows)

## Detected faults

Duration is last minus first abnormal sample time. A single-sample event is 0 s.

- **SENSOR_DROPOUT** — Sensor dropout (critical). Sensors aux_voltage_v. UTC interval 2025-01-01T00:10:50+00:00 to 2025-01-01T00:11:59+00:00. Duration 69 s across 70 abnormal samples. Worst value N/A . Threshold N/A .

## Limitations

Synthetic electric bus telemetry for a simplified nominal 24 V auxiliary system. No physical vehicle measurements were taken. Thresholds and severity levels are illustrative engineering assumptions and have no validation against ITRI specifications or safety standards.
