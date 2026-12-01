import streamlit as st
import pandas as pd
import plotly.express as px

from monitoring.rules_engine import evaluate_telemetry
from simulation.telemetry_generator import (
    generate_telemetry,
    initialize_simulation,
    advance_simulation
)
from ai.openrouter import generate_flight_assessment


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
    st.session_state.simulation = initialize_simulation()

if "simulation_running" not in st.session_state:
    st.session_state.simulation_running = False

if "telemetry_history" not in st.session_state:
    st.session_state.telemetry_history = []

if "assessment" not in st.session_state:
    st.session_state.assessment = None


# Simulation Controls
st.sidebar.header("Simulation Controls")

if st.session_state.simulation_running:
    if st.sidebar.button(
        "Pause Simulation",
        use_container_width=True
    ):
        st.session_state.simulation_running = False
        st.rerun()
else:
    if st.sidebar.button(
        "Start Simulation",
        type="primary",
        use_container_width=True
    ):
        st.session_state.simulation_running = True
        st.rerun()

if st.sidebar.button(
    "Reset Simulation",
    use_container_width=True
):
    st.session_state.simulation = initialize_simulation()
    st.session_state.telemetry_history = []
    st.session_state.simulation_running = False
    st.session_state.assessment = None
    st.rerun()


# Live Dashboard
@st.fragment(
    run_every="1s" if st.session_state.simulation_running else None
)
def live_dashboard():

    # Advance telemetry while the simulation is running.
    if st.session_state.simulation_running:
        advance_simulation(st.session_state.simulation)

    data = st.session_state.simulation["telemetry"]
    st.session_state.telemetry = data

    # Record historical measurements.
    history_entry = {
        "tick": st.session_state.simulation["total_ticks"],
        "battery_temp_c": data["battery_temp_c"],
        "motor_temp_c": data["motor_temp_c"],
        "wind_kt": data["wind_kt"],
        "battery_pct": data["battery_pct"],
        "altitude_ft": data["altitude_ft"],
        "airspeed_kt": data["airspeed_kt"],
        "scenario": data["scenario"]
    }

    # Avoid duplicate history entries during manual reruns.
    history = st.session_state.telemetry_history

    if not history or history[-1]["tick"] != history_entry["tick"]:
        history.append(history_entry)

    # Retain only the latest 300 readings.
    if len(history) > 300:
        del history[:-300]

    st.caption(
        f"Simulation: {'RUNNING' if st.session_state.simulation_running else 'PAUSED'} "
        f"| Elapsed: {st.session_state.simulation['total_ticks']} seconds "
        f"| Scenario: {data['scenario'].replace('_', ' ').title()}"
    )

    # Process telemetry----------

    data = st.session_state.telemetry

    # Evaluate telemetry using rules
    alerts = evaluate_telemetry(data)

    critical_alerts = [
        alert for alert in alerts
        if alert["severity"] == "critical"
    ]

    warning_alerts = [
        alert for alert in alerts
        if alert["severity"] == "warning"
    ]



    # Flight Situation Overview

    st.subheader("Flight Situation Overview")

    # Determine overall flight status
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

    # Custom dashboard styling
    st.markdown("""
    <style>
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
    </style>
    """, unsafe_allow_html=True)

    # Display status cards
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



    # Aircraft Telemetry

    st.subheader("Aircraft Telemetry")

    # Custom telemetry card styling
    st.markdown("""
    <style>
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
    </style>
    """, unsafe_allow_html=True)


    # Helper function for telemetry cards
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


    # First row: Flight measurements
    col1, col2, col3, col4 = st.columns(4)

    telemetry_card(
        col1, "📏", "ALTITUDE",
        f"{data['altitude_ft']:,}", "ft"
    )

    telemetry_card(
        col2, "✈️", "AIRSPEED",
        data["airspeed_kt"], "kt"
    )

    telemetry_card(
        col3, "↕️", "VERTICAL SPEED",
        data["vertical_speed_fpm"], "ft/min"
    )

    telemetry_card(
        col4, "💨", "WIND SPEED",
        data["wind_kt"], "kt"
    )


    st.write("")


    # Second row: Aircraft health
    col5, col6, col7 = st.columns(3)

    telemetry_card(
        col5, "🔋", "BATTERY TEMPERATURE",
        data["battery_temp_c"], "°C"
    )

    telemetry_card(
        col6, "⚡", "BATTERY CHARGE",
        data["battery_pct"], "%"
    )

    telemetry_card(
        col7, "🌡️", "MOTOR TEMPERATURE",
        data["motor_temp_c"], "°C"
    )


    # Flight information
    st.write("")

    with st.container(border=True):
        info1, info2 = st.columns(2)

        with info1:
            st.caption("FLIGHT PHASE")
            st.write(f"**{data['flight_phase'].title()}**")

        with info2:
            st.caption("PROPULSION STATUS")
            st.write(f"**{data['motor_status'].title()}**")



    # Temperature Monitoring

    st.subheader("Temperature Monitoring")

    temperature_data = pd.DataFrame({
        "Component": [
            "Battery",
            "Motor"
        ],
        "Temperature (°C)": [
            data["battery_temp_c"],
            data["motor_temp_c"]
        ]
    })

    # Create temperature chart
    fig = px.bar(
        temperature_data,
        x="Component",
        y="Temperature (°C)",
        color="Component",
        color_discrete_map={
            "Battery": "#00A6FF",
            "Motor": "#F59E0B"
        },
        text="Temperature (°C)",
        title="Aircraft Component Temperatures"
    )

    # Customize chart appearance
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0B1220",
        plot_bgcolor="#162235",
        font=dict(
            color="#E6EDF7",
            family="Arial"
        ),
        title=dict(
            font=dict(size=18),
            x=0.02
        ),
        xaxis_title="Aircraft Component",
        yaxis_title="Temperature (°C)",
        showlegend=False,
        margin=dict(l=20, r=20, t=80, b=20),
        height=350
    )

    # Customize bars and axes
    fig.update_traces(
        textposition="inside",
        insidetextanchor="middle",
        texttemplate="%{y:.1f} °C",
        textfont=dict(
            color="#FFFFFF",
            size=20,
            family="Arial"
        ),
        marker_line_width=0
    )

    fig.update_xaxes(
        showgrid=False,
        zeroline=False
    )

    fig.update_yaxes(
        gridcolor="#26374F",
        zeroline=False
    )

    # Display chart inside dashboard
    with st.container(border=True):
        st.plotly_chart(
            fig,
            use_container_width=True
        )




    # Monitoring Alerts

    st.subheader("Monitoring Alerts")

    # Alert panel styling
    st.markdown("""
    <style>
    .alert-card {
        background-color: #162235;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 12px;
        border: 1px solid #26374F;
    }

    .critical-card {
        border-left: 5px solid #EF4444;
    }

    .warning-card {
        border-left: 5px solid #F59E0B;
    }

    .alert-header {
        font-size: 13px;
        font-weight: 700;
        margin-bottom: 8px;
    }

    .critical-label {
        color: #EF4444;
    }

    .warning-label {
        color: #F59E0B;
    }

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


    # Display critical alerts
    if critical_alerts:

        st.markdown("#### 🔴 Critical Alerts")

        for alert in critical_alerts:

            st.markdown(f"""
            <div class="alert-card critical-card">
                <div class="alert-header critical-label">
                    CRITICAL
                    <span class="alert-type">
                        {alert['type']}
                    </span>
                </div>
                <div class="alert-message">
                    {alert['message']}
                </div>
            </div>
            """, unsafe_allow_html=True)


    # Display warning alerts
    if warning_alerts:

        st.markdown("#### 🟡 Warning Alerts")

        for alert in warning_alerts:

            st.markdown(f"""
            <div class="alert-card warning-card">
                <div class="alert-header warning-label">
                    WARNING
                    <span class="alert-type">
                        {alert['type']}
                    </span>
                </div>
                <div class="alert-message">
                    {alert['message']}
                </div>
            </div>
            """, unsafe_allow_html=True)


    # Display normal status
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



    # AI Flight Assessment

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

        if st.button(
            "🤖 Analyze Flight Conditions",
            type="primary",
            use_container_width=True
        ):
            with st.spinner("FlightAssist AI is analyzing the telemetry..."):
                try:
                    result = generate_flight_assessment(data, alerts)
                    st.session_state.assessment = result
                except Exception as error:
                    st.error(f"AI assessment failed: {error}")

        if st.session_state.assessment:
            st.divider()
            st.markdown("### AI-Generated Assessment")

            with st.container(border=True):
                st.markdown(st.session_state.assessment)


    #Footer
    st.divider()

    st.caption(
        "AAM FlightAssist AI | Advanced Air Mobility Hackathon "
        "| Simulated Demonstration"
    )


live_dashboard()
