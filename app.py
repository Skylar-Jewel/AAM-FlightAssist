import streamlit as st
import pandas as pd
import plotly.express as px
import time

from html import escape

from monitoring.rules_engine import evaluate_telemetry
from simulation.telemetry_generator import (
    initialize_simulation,
    advance_simulation,
    generate_telemetry,
    configure_simulation,
    VALID_SCENARIOS
)

from ai.openrouter import generate_flight_assessment

#AI Report guardrails 
MAX_ASSESSMENT_HISTORY = 5
ASSESSMENT_COOLDOWN_SECONDS = 30

# Page configuration
st.set_page_config(
    page_title="AAM FlightAssist AI",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# Dashboard Header
st.title("✈️ AAM FlightAssist AI")

st.markdown(
    "Intelligent Flight Monitoring & Decision Support"
)

st.caption(
    "ADVANCED AIR MOBILITY  |  FLIGHT OPERATIONS CENTER"
)

st.divider()


st.info(
    "Demonstration environment: all aircraft measurements "
    "are simulated. This application does not provide "
    "certified aircraft operating limits or flight authorization."
)


# Continuous Simulation State
if "simulation" not in st.session_state:
    st.session_state.simulation = initialize_simulation(mode="autonomous")

if "simulation_running" not in st.session_state:
    st.session_state.simulation_running = False

if "telemetry_history" not in st.session_state:
    st.session_state.telemetry_history = []

if "assessment" not in st.session_state:
    st.session_state.assessment = None

if "assessment_history" not in st.session_state:
    st.session_state.assessment_history = []

if "assessment_trigger_reason" not in st.session_state:
    st.session_state.assessment_trigger_reason = None

if "assessment_in_progress" not in st.session_state:
    st.session_state.assessment_in_progress = False

if "telemetry_mode" not in st.session_state:
    st.session_state.telemetry_mode = "Automatic"

if "manual_scenario" not in st.session_state:
    st.session_state.manual_scenario = "normal"

if "assessment_requested" not in st.session_state:
    st.session_state.assessment_requested = False

if "last_assessment_attempt" not in st.session_state:
    st.session_state.last_assessment_attempt = 0.0

#Simulation Controls-----------------------------------------
st.sidebar.header("Simulation Controls")

# This widget was missing, so telemetry_mode could never leave "Automatic".
st.sidebar.radio(
    "Telemetry Mode",
    options=["Automatic", "Manual"],
    key="telemetry_mode",
)

if st.session_state.telemetry_mode == "Manual":

    #Entering manual mode
    if st.session_state.simulation.get("mode") != "manual":
        st.session_state.simulation = configure_simulation(
            st.session_state.simulation,
            mode="manual",
            selected_scenario=st.session_state.manual_scenario,
        )
        st.session_state.simulation["telemetry"] = generate_telemetry(
            st.session_state.manual_scenario
        )
        st.session_state.simulation_running = False
        st.session_state.telemetry_history = []

    st.sidebar.caption(
        "Choose a scenario and apply it to load a single simulated telemetry snapshot."
    )

    selected_scenario = st.sidebar.selectbox(
        "Select Scenario",
        options=VALID_SCENARIOS,
        key="manual_scenario",
        format_func=lambda value: value.replace("_", " ").title(),
    )

    if st.sidebar.button(
        "Apply Scenario",
        type="primary",
        use_container_width=True,
    ):
        st.session_state.simulation = configure_simulation(
            st.session_state.simulation,
            mode="manual",
            selected_scenario=selected_scenario,
        )
        #Manual mode loads the chosen scenario immediately and then holds it
        st.session_state.simulation["telemetry"] = generate_telemetry(
            selected_scenario
        )
        st.session_state.telemetry_history = []
        st.rerun()

else:
    #Switching to automatic starts from the beginning of the autonomous sequence.
    if st.session_state.simulation.get("mode") != "autonomous":
        st.session_state.simulation = initialize_simulation(mode="autonomous")
        st.session_state.simulation_running = False
        st.session_state.telemetry_history = []

    st.sidebar.caption(
        "The simulator will progress through its predefined flight scenarios."
    )

    if st.session_state.simulation_running:
        if st.sidebar.button(
            "Stop Automatic Telemetry",
            use_container_width=True,
        ):
            st.session_state.simulation_running = False
            st.rerun()
    else:
        if st.sidebar.button(
            "Start Automatic Telemetry",
            type="primary",
            use_container_width=True,
        ):
            st.session_state.simulation_running = True
            st.rerun()


#Reset telemetry but don't bypass AI report cooldown
if st.sidebar.button("Reset Telemetry", use_container_width=True):

    if st.session_state.telemetry_mode == "Manual":

        reset_scenario = st.session_state.manual_scenario

        st.session_state.simulation = initialize_simulation(
            mode="manual",
            selected_scenario=reset_scenario,
        )

        st.session_state.simulation["telemetry"] = generate_telemetry(
            reset_scenario
        )

    else:

        st.session_state.simulation = initialize_simulation(
            mode="autonomous"
        )

    st.session_state.simulation_running = False
    st.session_state.telemetry_history = []

    st.session_state.assessment = None
    st.session_state.assessment_history = []
    st.session_state.assessment_trigger_reason = None

    st.session_state.assessment_in_progress = False
    st.session_state.assessment_requested = False

    # preserve last_assessment_attempt
    st.rerun()


#Dashboard CSS - reworked to inject once 
st.markdown("""
<style>
/* ---- Status cards ---- */
.status-card {
    background-color: #162235;
    border: 1px solid #26374F;
    border-radius: 12px;
    padding: 20px;
    min-height: 125px;
}
.status-label {
    color: #94A3B8;
    font-size: 14px;
    margin-bottom: 12px;
}
.status-value {
    font-size: 27px;
    font-weight: 700;
    color: #E6EDF7;
}
.status-footer {
    color: #64748B;
    font-size: 12px;
    margin-top: 8px;
}

/* ---- Telemetry cards ---- */
.telemetry-card {
    background-color: #162235;
    border: 1px solid #26374F;
    border-radius: 12px;
    padding: 18px;
    min-height: 115px;
}
.telemetry-label {
    color: #94A3B8;
    font-size: 13px;
    font-weight: 500;
    margin-bottom: 12px;
}
.telemetry-value {
    color: #E6EDF7;
    font-size: 25px;
    font-weight: 700;
}
.telemetry-unit {
    color: #94A3B8;
    font-size: 13px;
    font-weight: 400;
}
.telemetry-icon {
    font-size: 20px;
    margin-bottom: 8px;
}

/* ---- Alert cards ---- */
.alert-card {
    background-color: #162235;
    border-radius: 10px;
    padding: 16px 20px;
    margin-bottom: 12px;
    border: 1px solid #26374F;
}
.critical-card { border-left: 5px solid #EF4444; }
.warning-card  { border-left: 5px solid #F59E0B; }
.other-card    { border-left: 5px solid #38BDF8; }
.alert-header {
    font-size: 13px;
    font-weight: 700;
    margin-bottom: 8px;
}
.critical-label { color: #EF4444; }
.warning-label  { color: #F59E0B; }
.other-label    { color: #38BDF8; }
.alert-type {
    color: #94A3B8;
    font-size: 12px;
    margin-left: 8px;
}
.alert-message {
    color: #E6EDF7;
    font-size: 14px;
}
.no-alerts {
    background-color: #162235;
    border: 1px solid #22C55E;
    border-radius: 10px;
    padding: 20px;
    color: #22C55E;
    text-align: center;
}
</style>
""", unsafe_allow_html=True)


#Helpers
def alert_severity(alert):
    """Return the alert's severity lowercased, tolerating missing keys."""
    return str(alert.get("severity", "")).strip().lower()


def telemetry_card(column, icon, label, value, unit):
    with column:
        st.markdown(f"""
        <div class="telemetry-card">
            <div class="telemetry-icon">{icon}</div>
            <div class="telemetry-label">{label}</div>
            <div class="telemetry-value">
                {value}
                <span class="telemetry-unit">{unit}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)


def render_alert_cards(alerts_to_show, css_class, label_class, label_text):
    for alert in alerts_to_show:
        st.markdown(f"""
        <div class="alert-card {css_class}">
            <div class="alert-header {label_class}">
                {label_text}
                <span class="alert-type">
                    {escape(str(alert.get('type', 'unknown')))}
                </span>
            </div>
            <div class="alert-message">
                {escape(str(alert.get('message', '')))}
            </div>
        </div>
        """, unsafe_allow_html=True)


def request_assessment():
    """Button callback. Runs BEFORE the fragment reruns, so the fragment can
    skip advancing the simulation and the report uses the displayed tick."""
    st.session_state.assessment_requested = True

# Live Dashboard
@st.fragment(
    run_every="1s" if st.session_state.simulation_running else None
)
def live_dashboard():

    # Advance telemetry on timer ticks only
    if (
        st.session_state.simulation_running
        and not st.session_state.assessment_requested
    ):
        advance_simulation(st.session_state.simulation)

    data = st.session_state.simulation["telemetry"]

    # Record historical measurements
    history_entry = {
        "tick": st.session_state.simulation["total_ticks"],
        "battery_temp_c": data["battery_temp_c"],
        "motor_temp_c": data["motor_temp_c"],
        "wind_kt": data["wind_kt"],
        "battery_pct": data["battery_pct"],
        "altitude_ft": data["altitude_ft"],
        "airspeed_kt": data["airspeed_kt"],
        "scenario": data["scenario"],
    }

    # Avoid duplicate history entries
    history = st.session_state.telemetry_history

    if not history or history[-1]["tick"] != history_entry["tick"]:
        history.append(history_entry)

    #Retain only the latest 300 readings
    if len(history) > 300:
        del history[:-300]

    mode_label = st.session_state.telemetry_mode
    run_label = (
        "RUNNING" if st.session_state.simulation_running
        else "STOPPED" if mode_label == "Automatic"
        else "MANUAL SNAPSHOT"
    )
    st.caption(
        f"Mode: {mode_label} | Status: {run_label} "
        f"| Elapsed: {st.session_state.simulation['total_ticks']} seconds "
        f"| Scenario: {escape(str(data.get('scenario', 'unknown')).replace('_', ' ').title())}"
    )

    #Evaluate telemetry using rules
    alerts = evaluate_telemetry(data)
    current_tick = st.session_state.simulation["total_ticks"]

    critical_alerts = [a for a in alerts if alert_severity(a) == "critical"]
    warning_alerts = [a for a in alerts if alert_severity(a) == "warning"]
    other_alerts = [
        a for a in alerts
        if alert_severity(a) not in ("critical", "warning")
    ]

    # Flight Situation Overview--------------------------
    st.subheader("Flight Situation Overview")

    if critical_alerts:
        system_status = "CRITICAL"
        status_color = "#EF4444"
        status_icon = "🔴"
    elif warning_alerts:
        system_status = "WARNING"
        status_color = "#F59E0B"
        status_icon = "🟡"
    else:
        system_status = "NORMAL"
        status_color = "#22C55E"
        status_icon = "🟢"

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(f"""
        <div class="status-card">
            <div class="status-label">SYSTEM STATUS</div>
            <div class="status-value" style="color: {status_color};">
                {status_icon} {system_status}
            </div>
            <div class="status-footer">
                Overall aircraft condition
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="status-card">
            <div class="status-label">CRITICAL ALERTS</div>
            <div class="status-value" style="color: #EF4444;">
                {len(critical_alerts)}
            </div>
            <div class="status-footer">
                High-priority abnormalities
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
        <div class="status-card">
            <div class="status-label">WARNING ALERTS</div>
            <div class="status-value" style="color: #F59E0B;">
                {len(warning_alerts)}
            </div>
            <div class="status-footer">
                Conditions requiring attention
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    #Aircraft telemetry
    st.subheader("Aircraft Telemetry")

    #First row: flight measurements
    col1, col2, col3, col4 = st.columns(4)

    telemetry_card(col1, "📏", "ALTITUDE", f"{data['altitude_ft']:,}", "ft")
    telemetry_card(col2, "✈️", "AIRSPEED", data["airspeed_kt"], "kt")
    telemetry_card(col3, "↕️", "VERTICAL SPEED", data["vertical_speed_fpm"], "ft/min")
    telemetry_card(col4, "💨", "WIND SPEED", data["wind_kt"], "kt")

    st.write("")

    #Second row: aircraft health
    col5, col6, col7 = st.columns(3)

    telemetry_card(col5, "🔋", "BATTERY TEMPERATURE", data["battery_temp_c"], "°C")
    telemetry_card(col6, "⚡", "BATTERY CHARGE", data["battery_pct"], "%")
    telemetry_card(col7, "🌡️", "MOTOR TEMPERATURE", data["motor_temp_c"], "°C")

    #Flight information
    st.write("")

    with st.container(border=True):
        info1, info2 = st.columns(2)

        with info1:
            st.caption("FLIGHT PHASE")
            st.write(f"**{data['flight_phase'].title()}**")

        with info2:
            st.caption("PROPULSION STATUS")
            st.write(f"**{data['motor_status'].title()}**")

    #Temperature monitoring
    st.subheader("Temperature Monitoring")

    temperature_data = pd.DataFrame({
        "Component": ["Battery", "Motor"],
        "Temperature (°C)": [data["battery_temp_c"], data["motor_temp_c"]],
    })

    fig = px.bar(
        temperature_data,
        x="Component",
        y="Temperature (°C)",
        color="Component",
        color_discrete_map={"Battery": "#00A6FF", "Motor": "#F59E0B"},
        text="Temperature (°C)",
        title="Aircraft Component Temperatures",
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0B1220",
        plot_bgcolor="#162235",
        font=dict(color="#E6EDF7", family="Arial"),
        title=dict(font=dict(size=18), x=0.02),
        xaxis_title="Aircraft Component",
        yaxis_title="Temperature (°C)",
        showlegend=False,
        margin=dict(l=20, r=20, t=80, b=20),
        height=350,
    )

    fig.update_traces(
        textposition="inside",
        insidetextanchor="middle",
        texttemplate="%{y:.1f} °C",
        textfont=dict(color="#FFFFFF", size=20, family="Arial"),
        marker_line_width=0,
    )

    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="#26374F", zeroline=False)

    with st.container(border=True):
        st.plotly_chart(
            fig,
            use_container_width=True,
            key="temperature_chart",
        )



    # Monitoring Alerts
    # Monitoring Alerts
    st.subheader("Monitoring Alerts")

    if critical_alerts:
        st.markdown("#### 🔴 Critical Alerts")

    render_alert_cards(
        critical_alerts,
        "critical-card",
        "critical-label",
        "CRITICAL",
    )

    if warning_alerts:
        st.markdown("#### 🟡 Warning Alerts")

    render_alert_cards(
        warning_alerts,
        "warning-card",
        "warning-label",
        "WARNING",
    )

    if other_alerts:
        st.markdown("#### 🔵 Other Alerts")

    render_alert_cards(
        other_alerts,
        "other-card",
        "other-label",
        "INFO",
    )

    if not alerts:
        st.markdown("""
        <div class="no-alerts">
            <strong>✓ NO ABNORMALITIES DETECTED</strong>
            <br>
            <span style="font-size: 13px; color: #94A3B8;">
                No alerts were generated by the current demonstration monitoring rules.
            </span>
        </div>
        """, unsafe_allow_html=True)

    # AI Flight Assessment- manual trigger

    st.divider()

    st.subheader("AI Flight Assessment")
    st.caption(
        "AI-powered interpretation of aircraft telemetry and monitoring alerts"
    )

    with st.container(border=True):
        st.markdown("### ✈️ FlightAssist AI")
        st.write(
            "Generate an AI assessment of the current simulated flight conditions. "
            "The assistant will interpret telemetry, review monitoring alerts, "
            "and identify potential areas requiring further verification."
        )

        st.info(
            "This assessment is for demonstration and decision-support purposes "
            "only. It does not provide flight authorization or certified operating guidance."
        )

    #Manual assessment button
    manual_requested = st.button(
        "🤖 Generate AI Assessment",
        type="primary",
        use_container_width=True,
        disabled=st.session_state.assessment_in_progress,
        on_click=request_assessment,
    )

    if (
        st.session_state.assessment_requested
        and not st.session_state.assessment_in_progress
    ):

        # Consume the request immediately to prevent duplicate execution.
        st.session_state.assessment_requested = False

        current_time = time.time()

        elapsed = (
            current_time - st.session_state.last_assessment_attempt
        )

        if elapsed < ASSESSMENT_COOLDOWN_SECONDS:

            remaining = int(
                ASSESSMENT_COOLDOWN_SECONDS - elapsed
            ) + 1

            st.warning(
                f"Please wait {remaining} seconds before generating "
                "another AI assessment."
            )

        else:

            # Record the attempt BEFORE calling OpenRouter.
            # Failed API calls also count toward the cooldown.
            st.session_state.last_assessment_attempt = current_time
            st.session_state.assessment_in_progress = True

            try:

                with st.spinner(
                    "FlightAssist AI is analyzing the current flight conditions..."
                ):

                    result = generate_flight_assessment(data, alerts)

                if not isinstance(result, str) or not result.strip():

                    raise ValueError(
                        "The assessment service returned an empty response."
                    )

                result = result.strip()

                st.session_state.assessment = result

                st.session_state.assessment_trigger_reason = (
                    "Manually requested using the telemetry displayed "
                    "at generation time."
                )

                st.session_state.assessment_history.append({
                    "tick": current_tick,
                    "scenario": str(data.get("scenario", "unknown")),
                    "alerts": len(alerts),
                    "assessment": result,
                    "trigger": "Manual user request",
                })

                # Retain only the latest five reports.
                st.session_state.assessment_history = (
                    st.session_state.assessment_history[
                        -MAX_ASSESSMENT_HISTORY:
                    ]
                )

                st.success("AI assessment generated successfully.")

            except Exception as error:

                st.error(
                    f"The AI assessment could not be generated: {error}"
                )

            finally:

                st.session_state.assessment_in_progress = False
    #Display latest assessment--------------------------------------
    if st.session_state.assessment:

        st.divider()

        st.markdown("### Latest AI-Generated Assessment")

        st.caption(
            st.session_state.assessment_trigger_reason
            or "Assessment generated from current telemetry."
        )

        with st.container(border=True):

            st.markdown(
                st.session_state.assessment
            )


    #Assessment history------------------------------------------
    if st.session_state.assessment_history:

        with st.expander("Previous AI Assessments"):

            for index, report in enumerate(
                reversed(st.session_state.assessment_history)
            ):

                st.markdown(
                    f"**Report {len(st.session_state.assessment_history) - index}**"
                )

                st.caption(
                    f"Tick: {report['tick']} | "
                    f"Scenario: {report['scenario'].replace('_', ' ').title()} | "
                    f"Active alerts: {report['alerts']}"
                )
                if report.get("trigger"):
                    st.caption(f"Trigger: {report['trigger']}")

                st.markdown(report["assessment"])

                st.divider()

    st.caption(
        "AAM FlightAssist AI | Advanced Air Mobility Hackathon "
        "| Simulated Demonstration"
    )


live_dashboard()
