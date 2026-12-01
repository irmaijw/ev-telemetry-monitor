from pathlib import Path

from streamlit.testing.v1 import AppTest

from app import telemetry_chart
from src.config import Scenario
from src.report_generator import generate_report
from src.simulator import SimulationConfig, simulate


def test_dashboard_generates_and_preserves_session_across_chart_changes():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run()
    assert not app.exception
    assert app.title[0].value == "EV Telemetry Monitor"
    assert len(app.selectbox(key="scenario").options) == 7
    assert not app.metric

    app.selectbox(key="scenario").select(Scenario.OVERVOLTAGE)
    app.button[0].click().run()
    assert not app.exception
    assert app.error[0].value == "FAIL"
    assert len(app.get("plotly_chart")) == 6
    assert len(app.get("download_button")) == 6
    assert [tab.label for tab in app.tabs] == [
        "Overview", "Telemetry Analysis", "Fault Events", "Data Quality", "Test Reports",
    ]
    report = app.session_state["report"]
    assert report.summary["fault_events"][0]["fault_code"] == "AUX_OV"

    app.multiselect[0].set_value(["aux_voltage_v"]).run()
    assert not app.exception
    assert len(app.get("plotly_chart")) == 1
    assert app.session_state["report"].summary["execution_id"] == report.summary["execution_id"]

    app.selectbox(key="scenario").select(Scenario.NORMAL)
    app.button[0].click().run()
    assert not app.exception
    assert app.success[0].value == "PASS"
    assert app.session_state["report"].summary["execution_id"] != report.summary["execution_id"]


def test_combined_session_filters_and_chart_controls_preserve_report():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run()
    app.selectbox(key="scenario").select(Scenario.COMBINED)
    app.button[0].click().run()
    assert not app.exception
    assert app.error[0].value == "FAIL"
    report = app.session_state["report"]
    assert [event["fault_code"] for event in report.summary["fault_events"]] == ["AUX_UV", "AUX_OC", "COMP_OT"]
    assert len(app.get("progress")) == 2

    app.multiselect[0].set_value(["aux_voltage_v", "aux_current_a"])
    app.multiselect[1].set_value(["AUX_OC"])
    app.multiselect[2].set_value(["high"])
    app.multiselect[3].set_value(["aux_current_a"])
    app.selectbox(key="chart-layout").select("Single column")
    app.radio[0].set_value("Sample range").run()
    assert not app.exception
    assert any("1 of 3 events displayed" in item.value for item in app.markdown)
    assert len(app.get("plotly_chart")) == 2
    app.slider[0].set_value((100, 550)).run()
    assert not app.exception
    app.radio[0].set_value("Fault interval").run()
    assert not app.exception
    app.selectbox(key=f"event-{report.summary['execution_id']}").select(1).run()
    assert not app.exception
    assert any("Affected sensors · Auxiliary current" in item.value for item in app.caption)
    assert app.session_state["report"].summary["execution_id"] == report.summary["execution_id"]
    assert app.session_state["report"].archive == report.archive


def test_dropout_plot_preserves_gaps_and_marks_the_detection_interval():
    report = generate_report(simulate(SimulationConfig(Scenario.DROPOUT)))
    chart = telemetry_chart(report.processed.data, report.summary["fault_events"], "aux_voltage_v")
    assert chart.data[0].connectgaps is False
    assert all(value != value for value in chart.data[0].y[650:720])
    low, high, fault = chart.layout.shapes
    assert (low.y0, high.y0) == (21, 28)
    assert fault.x0.isoformat() == report.summary["fault_events"][0]["start_timestamp"]
    assert fault.x1.isoformat() == report.summary["fault_events"][0]["end_timestamp"]
    assert report.summary["energy"]["coverage_pct"] < 100
