# Engineering validation report

## Objective

Verify the synthetic 24 V auxiliary telemetry pipeline against controlled fault injections.

## Configuration and method

Each scenario used seed 42, 1,000 samples, a 1 s sampling interval, and a 999 s observed span.
Default limits were below 21 V, above 28 V, above 20 A, and above 60 °C. Any missing required sensor reading triggered dropout.
Detection used processed readings independently of injection metadata. Agreement checks compared codes, affected sensors, session IDs, first and last abnormal timestamps, and abnormal sample counts.
Each raw frame was reproduced from the same configuration. Independent numerical checks compared reported power, observed trapezoidal energy, and time coverage with calculations from raw samples.

## Results

| Scenario | Samples | Expected codes | Detected codes | Expected | Actual | Completeness | Energy coverage | Ground truth |
|---|---:|---|---|---|---|---:|---:|---|
| normal | 1000 | None | None | PASS | PASS | 100.00% | 100.00% | Match |
| auxiliary undervoltage | 1000 | AUX_UV | AUX_UV | FAIL | FAIL | 100.00% | 100.00% | Match |
| auxiliary overvoltage | 1000 | AUX_OV | AUX_OV | FAIL | FAIL | 100.00% | 100.00% | Match |
| auxiliary overcurrent | 1000 | AUX_OC | AUX_OC | FAIL | FAIL | 100.00% | 100.00% | Match |
| component overheating | 1000 | COMP_OT | COMP_OT | FAIL | FAIL | 100.00% | 100.00% | Match |
| sensor dropout | 1000 | SENSOR_DROPOUT | SENSOR_DROPOUT | FAIL | FAIL | 98.25% | 92.89% | Match |
| combined electrical faults | 1000 | AUX_UV, AUX_OC, COMP_OT | AUX_UV, AUX_OC, COMP_OT | FAIL | FAIL | 100.00% | 100.00% | Match |

See [validation_summary.csv](validation_summary.csv) for machine-readable results.

## Energy and data quality

The power and energy numerical comparisons completed for every scenario. The dropout case had 98.25% valid sensor readings and 92.89% energy time coverage. Completeness counts individual sensor cells. Energy time coverage requires valid voltage and current at both ends of each interval.

## Limitations

The model uses synthetic signals and illustrative thresholds. Results cover the defined scenarios and configurations. Hardware behavior, measurement accuracy, and safety compliance were outside the validation scope.

## Conclusion

7 of 7 scenarios matched the injected ground truth and the expected session status.
