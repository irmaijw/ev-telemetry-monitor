# Engineering test plan

## Objective and environment

Verify that deterministic synthetic acquisition produces traceable telemetry, electrical measurements, fault events, and consistent engineering verdicts. The recorded run used Windows, Python 3.11.18, NumPy 1.26.4, Pandas 2.2.3, Streamlit 1.67.0, Plotly 7.2.0, and Pytest 9.2.0.

## Configurations and acceptance criteria

The default scenario matrix uses 1,000 samples, seed 42, and 1 s between samples. The expected event window includes its first affected row and ends one row before its exclusive upper bound.

| Scenario | Injection over default zero-based rows | Expected events |
|---|---|---|
| Normal | No injection | None |
| Auxiliary undervoltage | Voltage 19.5 V, rows 200–349 | AUX_UV |
| Auxiliary overvoltage | Voltage 30.5 V, rows 200–349 | AUX_OV |
| Auxiliary overcurrent | Current 24 A, rows 300–499 | AUX_OC |
| Component overheating | Temperature 68 °C, rows 400–599 | COMP_OT |
| Sensor dropout | Missing voltage, rows 650–719 | SENSOR_DROPOUT |
| Combined electrical faults | Overlapping undervoltage, overcurrent, and overheating windows | AUX_UV, AUX_OC, COMP_OT |

- Events must match expected codes, sensors, session IDs, bounds, and abnormal sample counts. Normal must pass and each injected-fault scenario must fail.
- Exactly-on-limit values are accepted. Missing and invalid readings remain gaps, and any critical quality finding fails the session.
- Power and trapezoidal energy must match independent calculations. Dropout must lower time coverage.
- A repeated configuration must produce equal raw frames. CSV, JSON, Markdown, and ZIP must agree on run identity and verdict where applicable.
- AppTest must verify generation, a retained execution ID across chart control changes, PASS/FAIL states, and download control availability.

## Executed checks

`python -B -m pytest -q` passed **38 tests**. The suite covers simulator configuration, malformed data, irregular timing, threshold boundaries, event grouping, report serialization and ZIP contents, and dashboard behavior. AppTest also checks fault filtering, chart layout, sample ranges, fault-interval inspection, and execution ID stability across those interactions. `python -B -m validate` found **7 of 7** scenarios in agreement with injected ground truth and expected verdicts. The dropout case retained 98.25% valid sensor readings and 92.89% valid energy integration time. See the [validation report](../reports/validation_report.md).

## Manual acceptance checklist

- [ ] Open the dashboard in a browser and verify the initial view and layout at typical desktop widths.
- [ ] Generate Normal, Auxiliary overvoltage, Sensor dropout, and Combined electrical faults and compare with the results matrix.
- [ ] Check chart hover labels, threshold lines, fault bands, and the voltage and power gaps in the dropout run.
- [ ] Download all individual artifacts and the ZIP through the browser. Compare the execution ID with the dashboard and confirm that spreadsheet software displays the CSV columns correctly.
- [x] Capture the four dashboard views for the portfolio.

Automated interface checks do not establish browser layout, hover interaction, or download delivery. Hardware accuracy, automotive compliance, and broader fault coverage remain outside this test plan.
