# EV Telemetry Monitoring & Fault Detection System

This project simulates a nominal 24 V electric bus auxiliary circuit and follows a test session from acquisition through validation, fault investigation, and report export. It demonstrates how a test engineer can reproduce a run, investigate an electrical anomaly, and trace the verdict back to the corresponding samples.

This independent educational simulation uses synthetic telemetry and illustrative electrical limits and severity assignments. The project has no ITRI affiliation, endorsement, or validation.

## Workflow

```mermaid
flowchart LR
    A[Scenario, seed, sample interval] --> B[NumPy simulator]
    B --> C[Raw telemetry]
    B --> T[Injection ground truth]
    C --> D[Pandas validation and electrical calculations]
    D --> E[Fault detection and event consolidation]
    D --> F[Report generator]
    E --> F
    F --> G[Streamlit dashboard and artifact downloads]
    E --> H[Engineering validation]
    T --> H
```

The modeled auxiliary circuit represents low-voltage loads such as lighting, controls, and cooling equipment. A sensor measures the rail voltage and another measures aggregate load current. Temperature and speed provide operating context. The model uses a repeatable drive-cycle profile with noise and interval-based fault injections. The high-voltage traction system is outside its scope.

- Seven seeded scenarios with configurable acquisition timing.
- Validation of sensor readings, timestamps, and session identity.
- Six selectable Plotly charts with sample-range and fault-interval views, threshold lines, and visible missing-data gaps.
- Consolidated fault events with code, severity, and sensor filters, plus engineering verdicts, energy coverage, and CSV, Markdown, JSON, and ZIP exports.

## Measurements and rules

| Telemetry field | Unit | Meaning |
|---|---|---|
| `timestamp` | UTC | Acquisition time |
| `session_id` | — | Reproducible simulation identity |
| `aux_voltage_v` | V | Auxiliary rail voltage |
| `aux_current_a` | A | Aggregate auxiliary load current |
| `component_temp_c` | °C | Simulated component temperature |
| `vehicle_speed_kmh` | km/h | Simulated vehicle speed |
| `aux_power_w` | W | Voltage × current |
| `aux_energy_wh` | Wh | Cumulative observed energy |
| `data_source` | — | Synthetic classification |

Validated readings trigger undervoltage below 21 V, overvoltage above 28 V, overcurrent above 20 A, or overheating above 60 °C. Equality is accepted. Missing required sensor readings trigger dropout. Consecutive abnormal samples for a rule form one event. Duration is last minus first abnormal timestamp, so a single-sample event lasts zero seconds. Any detected fault or critical quality finding yields **FAIL**.

Power is `P = V × I`. Each adjacent pair of valid power readings contributes `(P₁ + P₂) / 2 × elapsed seconds / 3600` Wh. Intervals with missing or invalid endpoints are excluded. Coverage divides valid integration time by elapsed session time. Partial coverage leaves total session energy unknown.

## Verified results

The complete automated suite passed **38 tests**. The seven-scenario engineering check independently verified power, observed energy, coverage, and reproducibility. Each row used seed 42, 1,000 samples, and a 1 s interval. All detected events agreed with injection ground truth on code, affected sensor, session ID, timestamps, and abnormal sample count.

| Scenario | Detected codes | Result | Completeness | Energy coverage |
|---|---|---|---:|---:|
| Normal | None | PASS | 100% | 100% |
| Auxiliary undervoltage | AUX_UV | FAIL | 100% | 100% |
| Auxiliary overvoltage | AUX_OV | FAIL | 100% | 100% |
| Auxiliary overcurrent | AUX_OC | FAIL | 100% | 100% |
| Component overheating | COMP_OT | FAIL | 100% | 100% |
| Sensor dropout | SENSOR_DROPOUT | FAIL | 98.25% | 92.89% |
| Combined electrical faults | AUX_UV, AUX_OC, COMP_OT | FAIL | 100% | 100% |

See the [validation report](reports/validation_report.md), [results CSV](reports/validation_summary.csv), and [test plan](docs/test_plan.md).

## Dashboard Preview

The Streamlit theme is defined in [.streamlit/config.toml](.streamlit/config.toml). The captures show synthetic sessions generated with the default test settings.

### Normal Operation

![Normal session overview showing PASS and measurement cards](screenshots/01_normal_dashboard.png)

The overview displays the session verdict, latest readings, observed auxiliary energy, and measurement coverage.

### Electrical Fault Detection

![Combined-fault session showing FAIL and three consolidated events](screenshots/02_fault_detection.png)

The fault table records event severity, timing, thresholds, and abnormal sample counts. Code, severity, and sensor filters narrow the event list.

### Interactive Telemetry Analysis

![Telemetry charts showing dashed limits and shaded fault intervals](screenshots/03_telemetry_analysis.png)

Select measurements, adjust the sample range, or focus on a detected event. Dashed lines mark configured limits and shaded regions mark fault intervals.

### Engineering Test Reports

![Test Reports view showing traceability identifiers and export controls](screenshots/04_engineering_report.png)

The engineering summary shows the verdict and run identifiers. Export the full ZIP or download the individual CSV, JSON, and Markdown files.

## Setup and use

The verified stack is Python 3.11.18, NumPy 1.26.4, Pandas 2.2.3, Streamlit 1.67.0, Plotly 7.2.0, and Pytest 9.2.0. Run these commands in a Conda-enabled terminal from the repository root. If you already have the project environment, activate it and skip creation and installation.

```sh
conda create -n ev_telemetry python=3.11
conda activate ev_telemetry
python -m pip install -r requirements.txt
```

```sh
python -m streamlit run app.py --server.headless=true --browser.gatherUsageStats=false
```

Open `http://localhost:8501`, configure a scenario, and select **Generate Test Session**. Review the verdict, inspect telemetry and fault events, then export artifacts under **Test Reports**.

```sh
python -B -m pytest -q
python -B -m validate
```

The validation command regenerates the results and four example bundles. Telemetry, scenario results, and session IDs are reproducible with the pinned stack. Execution IDs are regenerated to distinguish report instances.

## Engineering report examples

Each folder contains one processed telemetry CSV, a fault-event CSV, a JSON summary, and a Markdown report. The dashboard additionally offers the raw CSV and a full ZIP for each generated session.

- [Normal operation](reports/examples/normal)
- [Auxiliary overvoltage](reports/examples/auxiliary_overvoltage)
- [Sensor dropout](reports/examples/sensor_dropout)
- [Combined electrical faults](reports/examples/combined_electrical_faults)

## Repository structure

```text
app.py             Streamlit interface and interactive charts
.streamlit/        Reproducible light theme and app settings
validate.py        Scenario validation and evidence regeneration
src/               Configuration, simulator, processor, detector, reports
tests/             Engineering, export, and Streamlit AppTest checks
docs/              Architecture, test plan, data dictionary, interview guide
reports/           Validation evidence and example report bundles
data/              Workspace for local telemetry and test scratch files
screenshots/       Light-theme dashboard captures
requirements.txt   Pinned environment
```

## Limitations and future work

The drive cycle, sensor behavior, and fault profiles are simplified. No hardware, physical measurements, automotive safety validation, or production diagnostic calibration was involved. Rules operate on sampled values with immediate transitions and give no estimate of energy through gaps. Future work could add timestamp-gap policies for irregular acquisitions, hysteresis and dwell criteria, measured-data adapters, and an authorized hardware validation plan.

[Architecture](docs/architecture.md) · [Data dictionary](docs/data_dictionary.md) · [Interview guide](docs/interview_guide.md)
