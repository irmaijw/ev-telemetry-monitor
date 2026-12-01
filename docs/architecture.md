# System architecture

The pipeline evaluates a synthetic nominal 24 V auxiliary bus through four stages: acquisition, validation, detection, and reporting. The Streamlit app orchestrates them through the reporting entry point.

| Component | Responsibility |
|---|---|
| `src/config.py` | Defines scenarios, source schema, plausibility bounds, and default fault limits |
| `src/simulator.py` | Uses NumPy to synthesize a drive cycle, add seeded noise, and inject fixed fault windows |
| `src/data_processor.py` | Validates schema, readings, timestamps, and session identity, then derives engineering measurements |
| `src/fault_detector.py` | Evaluates rule masks, consolidates contiguous rows, and applies the session verdict |
| `src/report_generator.py` | Runs validation and detection once per report, then exports consistent summaries and artifacts |
| `app.py` | Collects configuration, stores the report in Streamlit session state, plots results, and exposes downloads |
| `validate.py` | Checks reproducibility, numerical results, and event agreement against independent injection metadata |

## Simulation and acquisition

The simulated cycle uses a cosine speed/load profile with bounded seeded noise. A fixed UTC origin and a configured interval define the sample timeline. A deterministic hash of the scenario, seed, count, effective sampling interval, and model version identifies equivalent simulations. Fault injections replace selected sensor readings over defined fractional sample ranges. Injection metadata records the first and last affected timestamps and is used by verification tooling.

## Processing and fault detection

The processor preserves input row order and reports zero-based row positions. Implausible measurements are masked in the processed frame. A separate missing-value mask preserves the distinction between absent source readings and values rejected by validation. An ambiguous timeline prevents timed fault detection and energy integration and produces a failing status.

The detector builds one mask per rule and consolidates consecutive abnormal rows into events. Rules can overlap. The worst measurement is the event minimum for undervoltage and the maximum for upper-limit violations. Duration measures the span of abnormal observations. Integration uses elapsed time and adjacent valid power endpoints. Missing endpoint pairs create gaps in the cumulative series.

## Reporting and presentation

One report object supplies the dashboard, JSON, Markdown, CSV exports, and ZIP. A fresh execution ID distinguishes report instances while preserving the reproducible session ID. Both identifiers appear in the dashboard, report filenames, summaries, and exported rows where rows exist. The report session ID column preserves bundle provenance even when an input row has an invalid session ID. The dashboard keeps the report in session state and reuses it when users change chart controls or download files.

## Tradeoffs

Fixed intervals and explicit thresholds make default scenarios repeatable and their predictions auditable. Hard bounds and immediate rule transitions keep the implementation simple. Real acquisition would require signal calibration, a sampling-gap policy, and engineering review of fault thresholds and timing. The application uses Markdown tables to remain compatible with the installed PyArrow and NumPy versions and keeps a report bundle in memory for the active browser session.
