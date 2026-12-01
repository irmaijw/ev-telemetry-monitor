"""Streamlit interface for synthetic electric bus testing and validation."""

from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.config import Scenario, Thresholds
from src.report_generator import ENERGY_METHOD, FAULT_DURATION, LIMITATIONS, MEASUREMENTS, generate_report
from src.simulator import SimulationConfig, simulate


THRESHOLDS = Thresholds()
REFERENCE_LINES = {
    "aux_voltage_v": [(THRESHOLDS.undervoltage_v, "Undervoltage"), (THRESHOLDS.overvoltage_v, "Overvoltage")],
    "aux_current_a": [(THRESHOLDS.overcurrent_a, "Overcurrent")],
    "component_temp_c": [(THRESHOLDS.overheating_c, "Overheating")],
}


def scenario_label(scenario):
    return scenario.replace("_", " ").capitalize()


def display_value(value, unit="", digits=2):
    if pd.isna(value):
        return "N/A"
    return f"{value:,.{digits}f}{' ' + unit if unit else ''}"


def show_table(frame):
    """Render a table without requiring PyArrow's NumPy 2 runtime."""
    def row(values):
        cells = (str(value).replace("|", r"\|").replace("\n", " ") if pd.notna(value) else "N/A"
                 for value in values)
        return "| " + " | ".join(cells) + " |"

    st.markdown("\n".join([
        row(frame.columns), row(["---"] * len(frame.columns)),
        *(row(values) for values in frame.itertuples(index=False, name=None)),
    ]))


def telemetry_chart(data, events, column, time_range=None):
    label, unit = MEASUREMENTS[column]
    figure = go.Figure(go.Scatter(
        x=data["timestamp"], y=data[column], mode="lines", name=label,
        line={"color": "#2563B0", "width": 2}, connectgaps=False,
        hovertemplate=f"%{{x|%Y-%m-%d %H:%M:%S.%L}} UTC<br>{label} · %{{y:.3f}} {unit}<extra></extra>",
    ))
    for value, rule in REFERENCE_LINES.get(column, ()):
        figure.add_hline(y=value, line_dash="dash", line_color="#D97706",
                         annotation_text=f"{rule} · {value:g} {unit}")
    for event in events:
        if column not in event["sensor_columns"]:
            continue
        start = pd.Timestamp(event["start_timestamp"])
        end = pd.Timestamp(event["end_timestamp"])
        if start == end:
            figure.add_vline(x=start, line_color="#C03939", line_dash="dot")
        else:
            figure.add_vrect(x0=start, x1=end, fillcolor="#C03939", opacity=0.14, line_width=0, layer="below")
    figure.update_layout(
        title=label, xaxis_title="Sample time (UTC)", yaxis_title=unit,
        template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font={"family": "Arial, sans-serif", "color": "#163653"},
        title_font_size=17, height=320, margin={"l": 54, "r": 24, "t": 48, "b": 54},
        hoverlabel={"bgcolor": "#163653", "font_color": "#FFFFFF"},
        dragmode="zoom",
    )
    figure.update_xaxes(gridcolor="#DCE4EC", range=time_range, automargin=True)
    figure.update_yaxes(gridcolor="#DCE4EC", automargin=True)
    return figure


def latest_range(column, value):
    limits = REFERENCE_LINES.get(column)
    if not limits or pd.isna(value):
        return "", ""
    if column == "aux_voltage_v" and value < THRESHOLDS.undervoltage_v:
        return "Below lower limit", "fault"
    if value > limits[-1][0]:
        return "Above upper limit", "fault"
    return "Within configured limits", "normal"


def show_overview(report):
    summary = report.summary
    latest = report.processed.data.tail(1)
    cards = []
    for column, (label, unit) in MEASUREMENTS.items():
        if column == "aux_energy_wh":
            continue
        value = latest[column].iat[0] if len(latest) else None
        note, tone = latest_range(column, value)
        cards.append((label, display_value(value, unit), f"Latest sample · {note}" if note else "Latest sample", tone))
    cards.extend([
        ("Observed auxiliary energy", display_value(summary["energy"]["observed_wh"], "Wh"), "Cumulative observed", ""),
        ("Detected fault events", str(len(summary["fault_events"])), "Session total", ""),
        ("Data completeness", display_value(summary["data_quality"]["completeness_pct"], "%"), "Valid required readings", ""),
        ("Energy coverage", display_value(summary["energy"]["coverage_pct"], "%"), "Share of elapsed time integrated", ""),
    ])
    markup = "".join(
        f'<div class="ev-kpi"><div>{escape(label)}</div><strong>{escape(value)}</strong>'
        f'<small class="{tone}">{escape(note)}</small></div>'
        for label, value, note, tone in cards
    )
    st.html(
        """<style>
        .ev-kpis {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));gap:10px}
        .ev-kpi {background:#fff;border:1px solid #DCE4EC;border-top:2px solid #2563B0;
                 border-radius:6px;padding:10px 14px;color:#163653}
        .ev-kpi strong {display:block;font-size:1.45rem;font-variant-numeric:tabular-nums}
        .ev-kpi small {color:#64748B}
        .ev-kpi small.normal {color:#25836B}
        .ev-kpi small.fault {color:#C03939}
        </style>"""
        f'<section class="ev-kpis" aria-label="Session measurements">{markup}</section>'
    )

    st.markdown(f"**Engineering interpretation**  \n{summary['interpretation']}")
    st.caption(ENERGY_METHOD)
    statistics = pd.DataFrame.from_dict(summary["statistics"], orient="index")
    statistics.insert(0, "Measurement", [MEASUREMENTS[column][0] for column in statistics.index])
    st.subheader("Measurement statistics")
    show_table(statistics.round(3))


def show_quality(summary):
    quality = summary["data_quality"]
    energy = summary["energy"]
    for slot, label, value, detail in (
        (st.container(border=True), "Data completeness", quality["completeness_pct"],
         f"{quality['valid_sensor_readings']:,} of {quality['expected_sensor_readings']:,} required readings valid"),
        (st.container(border=True), "Energy time coverage", energy["coverage_pct"],
         f"{display_value(energy['valid_integration_s'], 's')} of {display_value(energy['elapsed_s'], 's')} integrated"),
    ):
        slot.markdown(f"**{label} · {display_value(value, '%')}**")
        if value is not None:
            slot.progress(max(0.0, min(value / 100, 1.0)))
        slot.caption(detail)
    st.caption("Completeness counts valid readings across the four required sensors. " + ENERGY_METHOD)
    if quality["validation_error"]:
        st.error(quality["validation_error"])
    if quality["issues"]:
        findings = pd.DataFrame(quality["issues"])
        show_table(findings.drop(columns="rows").rename(columns={
            "code": "Finding", "column": "Field", "row_count": "Flagged rows",
        }))
        st.caption("The JSON summary includes the zero-based row positions for each finding.")
    else:
        st.success("No missing or invalid sensor readings, timestamp anomalies, or other validation findings.")


def show_downloads(report):
    labels = {
        "raw_telemetry.csv": "Raw telemetry CSV",
        "processed_telemetry.csv": "Processed telemetry CSV",
        "fault_events.csv": "Fault event CSV",
        "summary.json": "Structured summary JSON",
        "report.md": "Engineering report Markdown",
    }
    mime = {"csv": "text/csv", "json": "application/json", "md": "text/markdown"}
    summary = report.summary
    st.subheader("Engineering test summary")
    st.markdown(f"**Verdict:** {summary['status']} · **Session ID:** `{summary['session_id']}`  \n"
                f"**Execution ID:** `{summary['execution_id']}`")
    st.write(summary["interpretation"])
    st.caption(
        f"Seed {summary['configuration']['seed']} · "
        f"{len(summary['fault_events'])} fault events · "
        f"{display_value(summary['data_quality']['completeness_pct'], '%')} data completeness · "
        f"{display_value(summary['energy']['coverage_pct'], '%')} energy coverage"
    )
    issues = summary["data_quality"]["issues"]
    if issues:
        st.markdown("**Data quality findings**")
        for issue in issues:
            st.caption(f"{issue['code']} · {issue['column']} · {issue['row_count']} flagged rows")
    else:
        st.caption("No data quality findings.")
    st.download_button(
        "Download complete report (ZIP)", report.archive,
        file_name=f"{summary['session_id']}-{summary['execution_id']}.zip",
        mime="application/zip", on_click="ignore", type="primary",
    )
    st.markdown("**Individual files**")
    slots = st.columns(2)
    for index, (filename, data) in enumerate(report.artifacts.items()):
        suffix = filename.rsplit("-", 1)[-1]
        slots[index % 2].download_button(labels[suffix], data, file_name=filename,
                                        mime=mime[suffix.rsplit(".", 1)[-1]], on_click="ignore", key=suffix)


def event_label(event):
    start = pd.Timestamp(event["start_timestamp"])
    return f"{event['fault_code']} · {start.strftime('%H:%M:%S.%f').rstrip('0').rstrip('.')} UTC"


def show_telemetry(report):
    summary = report.summary
    events = summary["fault_events"]
    data = report.processed.data
    st.caption("Dashed lines mark operating limits. Shaded bands and dotted markers identify detected faults on affected sensors.")
    controls, layout = st.columns([3, 1])
    measurements = controls.multiselect(
        "Measurements", list(MEASUREMENTS), default=list(MEASUREMENTS),
        format_func=lambda column: MEASUREMENTS[column][0],
    )
    chart_layout = layout.selectbox("Chart layout", ["Two columns", "Single column"], key="chart-layout")
    if data.empty or not summary["data_quality"]["timeline_usable"]:
        st.warning("A usable session timeline is required to display telemetry.")
        return

    time_range = None
    if len(data) > 1:
        timestamps = data["timestamp"]
        view_modes = ["Full session", "Sample range"]
        if events:
            view_modes.append("Fault interval")
        time_view = st.radio("Time view", view_modes, horizontal=True)
        if time_view == "Sample range":
            first, last = st.slider(
                "Sample range (one-based)", min_value=1, max_value=len(data), value=(1, len(data)),
                key=f"range-{summary['execution_id']}",
            )
            if first == last:
                st.caption("Select two distinct sample positions to set the chart range.")
            else:
                time_range = (timestamps.iat[first - 1], timestamps.iat[last - 1])
        elif time_view == "Fault interval":
            selected = st.selectbox("Inspect fault event", range(len(events)), key=f"event-{summary['execution_id']}",
                                    format_func=lambda index: event_label(events[index]))
            event = events[selected]
            start, end = pd.Timestamp(event["start_timestamp"]), pd.Timestamp(event["end_timestamp"])
            padding = pd.Timedelta(seconds=max(summary["sampling_interval_s"] * 5, event["duration_s"] * 0.1))
            time_range = (max(start - padding, timestamps.iat[0]), min(end + padding, timestamps.iat[-1]))
            st.caption("Affected sensors · " + ", ".join(MEASUREMENTS[sensor][0] for sensor in event["sensor_columns"]))

    if not measurements:
        st.info("Select a measurement to display a chart.")
    step = 2 if chart_layout == "Two columns" else 1
    for start in range(0, len(measurements), step):
        group = measurements[start:start + step]
        slots = st.columns(2) if len(group) == 2 else (st.container(),)
        for slot, column in zip(slots, group):
            slot.plotly_chart(
                telemetry_chart(data, events, column, time_range), key=f"chart_{column}",
                theme=None, width="stretch", config={"displaylogo": False, "doubleClick": "reset"},
            )


def show_faults(report):
    st.caption(FAULT_DURATION + " The measured value is the worst reading in the event, in the affected sensor’s units.")
    if not report.summary["data_quality"]["timeline_usable"]:
        st.warning("A usable session timeline is required for event detection.")
        return
    if report.events.empty:
        st.success("No fault events detected.")
        return

    events = report.events
    execution = report.summary["execution_id"]
    codes, levels, sensors = st.columns(3)
    code = codes.multiselect("Fault code", sorted(events["fault_code"].unique()), key=f"codes-{execution}")
    severity = levels.multiselect("Severity", sorted(events["severity"].unique()), key=f"levels-{execution}")
    affected = report.events["sensor_columns"].str.split(", ")
    sensor = sensors.multiselect(
        "Affected sensor", sorted({sensor for row in affected for sensor in row}),
        format_func=lambda item: MEASUREMENTS[item][0], key=f"sensors-{execution}",
    )
    mask = pd.Series(True, index=events.index)
    if code:
        mask &= events["fault_code"].isin(code)
    if severity:
        mask &= events["severity"].isin(severity)
    if sensor:
        mask &= affected.map(lambda row: bool(set(sensor).intersection(row)))
    filtered = events.loc[mask].drop(columns="session_id").copy()
    st.markdown(f"**{len(filtered):,} of {len(events):,} events displayed**")
    if filtered.empty:
        st.info("No events match the selected filters.")
        return
    for column in ("start_timestamp", "end_timestamp"):
        filtered[column] = filtered[column].str.replace("T", " ", regex=False).str.removesuffix("+00:00")
    filtered["sensor_columns"] = filtered["sensor_columns"].map(
        lambda value: ", ".join(MEASUREMENTS[sensor][0] for sensor in value.split(", "))
    )
    show_table(filtered.rename(columns={
        "fault_code": "Code", "fault_type": "Fault type", "severity": "Severity",
        "start_timestamp": "Start (UTC)", "end_timestamp": "End (UTC)",
        "duration_s": "Duration (s)", "measured_value": "Worst value",
        "threshold": "Threshold", "sensor_columns": "Affected sensors",
        "abnormal_sample_count": "Abnormal samples",
    }))


def main():
    st.set_page_config(page_title="EV Telemetry Monitor", layout="wide", initial_sidebar_state="auto")
    st.title("EV Telemetry Monitor")
    st.caption("Vehicle Engineering & Validation  ·  SYNTHETIC DATA")

    with st.sidebar:
        st.header("Test configuration")
        with st.form("simulation"):
            scenario = st.selectbox("Test scenario", list(Scenario), format_func=scenario_label, key="scenario")
            seed = st.number_input("Random seed", min_value=0, max_value=2**53 - 1, value=42, step=1)
            count = st.number_input("Sample count", min_value=1000, max_value=100_000, value=1000, step=100)
            interval = st.number_input("Sampling interval (s)", min_value=0.001, max_value=3600.0,
                                       value=1.0, step=0.1, format="%.3f")
            submitted = st.form_submit_button("Generate Test Session", type="primary", width="stretch")
        st.subheader("Configured operating limits")
        for column, lines in REFERENCE_LINES.items():
            for value, label in lines:
                comparison = "<" if label == "Undervoltage" else ">"
                st.markdown(f"- {label} `{comparison} {value:g} {MEASUREMENTS[column][1]}`")
        st.markdown("- Dropout when a required sensor reading is missing.")
        st.caption("Illustrative limits. Equality is accepted at the listed thresholds.")

    if submitted:
        with st.spinner("Generating telemetry and validating the session"):
            run = simulate(SimulationConfig(scenario, seed, count, interval))
            st.session_state.report = generate_report(run, THRESHOLDS)

    report = st.session_state.get("report")
    st.caption(LIMITATIONS)
    if report is None:
        st.info("Configure and generate a test session to review telemetry, faults, and reports.")
        return

    summary = report.summary
    with st.container(border=True):
        identity, verdict = st.columns([4, 1])
        identity.markdown(f"**{scenario_label(summary['scenario'])}**")
        identity.caption(f"{summary['sample_count']:,} samples · "
                         f"{display_value(summary['test_duration_s'], 's')} elapsed · "
                         f"{summary['sampling_interval_s']:g} s sampling interval")
        if summary["status"] == "PASS":
            verdict.success("PASS")
        else:
            verdict.error("FAIL")
        st.markdown(f"**Session ID** `{summary['session_id']}` · **Execution ID** `{summary['execution_id']}`")
    overview, telemetry, faults, quality, downloads = st.tabs([
        "Overview", "Telemetry Analysis", "Fault Events", "Data Quality", "Test Reports",
    ])
    with overview:
        show_overview(report)
    with telemetry:
        show_telemetry(report)
    with faults:
        show_faults(report)
    with quality:
        show_quality(summary)
    with downloads:
        show_downloads(report)


if __name__ == "__main__":
    main()
