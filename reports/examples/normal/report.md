# EV Telemetry Engineering Test Report

- Session ID `SYN-c79461ff4c1b43bf3bf8`
- Execution ID `a189de3c7ed845339d61b523e4404d55`
- Scenario **Normal**
- Data source **synthetic**
- Random seed 42
- Requested sampling interval 1 s
- Effective sampling interval 1 s
- Configured samples 1000
- Received samples 1000
- Test duration 999.000 s
- Result **PASS**

Telemetry met the configured rules and passed data-quality checks.

## Illustrative thresholds

- Undervoltage below 21 V
- Overvoltage above 28 V
- Overcurrent above 20 A
- Overheating above 60 °C
- Dropout when any required sensor reading is missing

## Measurements

| Measurement | Unit | Valid samples | Min | Mean | Max | Sample SD |
|---|---|---:|---:|---:|---:|---:|
| Auxiliary voltage | V | 1000 | 23.711 | 24.199 | 24.697 | 0.235 |
| Auxiliary current | A | 1000 | 6.562 | 10.508 | 14.481 | 2.496 |
| Component temperature | °C | 1000 | 26.850 | 36.986 | 47.248 | 5.783 |
| Vehicle speed | km/h | 1000 | 0.042 | 32.994 | 65.989 | 22.989 |
| Auxiliary electrical power | W | 1000 | 161.490 | 253.787 | 348.756 | 58.266 |

- Observed auxiliary energy 70.450 Wh
- Valid integration time 999.000 s
- Energy time coverage 100.000%

Observed energy integrates adjacent valid power readings. Missing intervals are excluded, so partial coverage leaves total session energy unknown.

## Data quality

- Valid sensor readings 4000 of 4000
- Completeness 100.000%
- No validation findings.

## Detected faults

Duration is last minus first abnormal sample time. A single-sample event is 0 s.

No events detected.

## Limitations

Synthetic electric bus telemetry for a simplified nominal 24 V auxiliary system. No physical vehicle measurements were taken. Thresholds and severity levels are illustrative engineering assumptions and have no validation against ITRI specifications or safety standards.
