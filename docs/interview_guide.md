# Interview guide

## 30-second introduction

I built a synthetic electric bus telemetry pipeline for a nominal 24 V auxiliary system. It generates repeatable sensor data, validates readings and timestamps, calculates power and observed energy, and consolidates rule violations into fault events. A Streamlit dashboard links those events to the measurements and exports traceable engineering reports. Seven default scenarios matched their injected ground truth, and the automated suite passed 38 tests.

## Two-minute technical explanation

I started with the test question: given a seeded acquisition run, can I reproduce what happened and explain the verdict from the recorded evidence? The simulator generates voltage, current, temperature, and speed over a fixed UTC timeline. I inject faults over defined sample ranges and keep that metadata separate so the detector sees only processed telemetry.

I check required columns, sample order, timestamps, session identity, and plausible sensor bounds before analysis. Voltage measures electrical potential difference and current measures the rate of charge flow. Their product is electrical power in watts. Energy is the accumulation of power over time. With adjacent power samples, I approximate the area between them with a trapezoid and divide watt-seconds by 3,600 to get watt-hours. If either endpoint is invalid or missing, that interval is excluded. I report elapsed-time coverage alongside observed energy so the reader can see what fraction of the session contributed.

The detector applies strict threshold comparisons and merges consecutive abnormal samples into an event for each rule. It records the worst reading, affected sensors, first and last abnormal timestamps, and abnormal sample count. Critical data-quality findings or detected faults make the session fail. A deterministic session ID connects the measurements to their configuration, and an execution ID identifies the exported bundle. I verified seven default simulations against the injection records and checked the electrical calculations independently. The scope was synthetic validation, so physical accuracy and automotive safety limits would require separate engineering work.

## Potential technical questions

| Question | Concise answer |
|---|---|
| Why model a 24 V auxiliary circuit? | It gives a focused example of low-voltage measurements and load faults within an electric-bus testing workflow. |
| What are the main components? | NumPy simulation, Pandas validation and processing, rule-based detection, report generation, and Streamlit with Plotly. |
| How are voltage and current different? | Voltage is potential difference in volts. Current is charge flow in amperes. |
| How do you calculate auxiliary power? | Multiply a valid voltage and current at the same timestamp. The result is in watts. |
| How do you calculate energy from samples? | Multiply the average of adjacent power readings by the actual elapsed time, then divide by 3,600 for Wh. |
| Why use trapezoidal integration? | It accounts for each interval's elapsed time and approximates the change between its endpoints. |
| What happens when voltage is missing? | Power is unavailable at that time. Intervals that require that reading are excluded and a dropout event is recorded. |
| How does coverage differ from completeness? | Coverage is valid power integration time divided by elapsed time. Completeness is valid required sensor cells divided by expected cells. |
| How are invalid sensor values handled? | The processor flags them and masks them in processed telemetry. The associated quality finding affects the verdict. |
| What happens exactly at 21 V or 28 V? | Equality passes the voltage rule because the comparisons are strictly below or above the limits. |
| How do you define one event? | A contiguous run of abnormal samples for a rule. Different rules can overlap. |
| Why can an event have zero duration? | A single abnormal observation has identical start and end timestamps. The sample count records that observation. |
| How does fault injection work? | The simulator replaces selected sensor readings during fixed fractions of the sample timeline. |
| How do you avoid leaking expected answers into detection? | The simulator returns ground truth separately. Detection accepts processed telemetry, and verification compares its output with the injection record. |
| What happens with duplicate timestamps? | The processor flags them. Event timing and energy integration are unavailable, and the session fails. |
| What makes a run reproducible? | The pinned stack, fixed origin, seeded noise, and explicit scenario, sample count, and interval. |
| Why have two identifiers? | The session ID identifies an equivalent simulation configuration. The execution ID identifies a specific generated report bundle. |
| How did you verify the dashboard? | Streamlit AppTest exercised generation, verdicts, retained state, chart controls, and download controls. A separate server check verified HTTP startup. |
| How would you prepare this for physical testing? | Establish acquisition timing and synchronization, instrument calibration, approved electrical limits, and a supervised hardware test plan. |

## Limitations to discuss

The simulator uses a simplified drive cycle with bounded noise and fixed fault windows. The seven checks establish behavior under those scenarios. The exercise has no physical acquisition, calibration, vehicle correlation, or safety validation. Immediate thresholds can be sensitive to noise around a limit. Hysteresis, dwell criteria, and rate-aware handling of long sampling gaps are extensions for a future diagnostic design.

## 履歷專案描述

**電動巴士遙測監控與故障偵測系統**｜使用 Python、NumPy、Pandas、Streamlit 與 Plotly 建立 24 V 輔助電氣系統的合成遙測測試流程。實作電壓、電流與溫度門檻判定、異常事件整併、缺值檢查、梯形法累積能量與有效積分時間覆蓋率，並匯出具測試識別碼的工程報告。七種預設模擬情境均符合故障注入與預期判定，37 項自動化測試通過。
