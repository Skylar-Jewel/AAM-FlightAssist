import streamlit as st
import pandas as pd
import plotly.express as px

from monitoring.rules_engine import evaluate_telemetry
from simulation.telemetry_generator import generate_telemetry
from ai.openrouter import generate_flight_assessment


#Page configuration
st.set_page_config(
    page_title="AAM FlightAssist AI",
    layout="wide"
)

st.title("AAM FlightAssist AI")
st.caption(
    "Intelligent Flight Monitoring and Decision Support "
    "for Advanced Air Mobility"
)

st.info(
    "Demonstration environment: all aircraft measurements "
    "are simulated. This application does not provide "
    "certified aircraft operating limits or flight authorization."
)


#Session State
if "telemetry" not in st.session_state:
    st.session_state.telemetry = generate_telemetry("normal")

if "assessment" not in st.session_state:
    st.session_state.assessment = None


#Simulation controls
st.sidebar.header("Simulation Controls")

scenario_options = {
    "Normal Flight": "normal",
    "Battery Overheating": "battery_failure",
    "Weather Deterioration": "weather",
    "Motor Failure": "motor_failure",
    "Sensor Failure": "sensor_failure",
    "Multiple Abnormalities": "combined"
}

selected_scenario = st.sidebar.selectbox(
    "Select Flight Scenario",
    list(scenario_options.keys())
)

if st.sidebar.button("Generate Telemetry", use_container_width=True):

    scenario = scenario_options[selected_scenario]

    st.session_state.telemetry = generate_telemetry(scenario)

    # Clear previous AI assessment when new telemetry arises
    st.session_state.assessment = None

    st.rerun()


#Process telemetry----------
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


#Situation overview--------------
st.subheader("Flight Situation Overview")

col1, col2, col3 = st.columns(3)

if critical_alerts:
    col1.metric("System Status", "CRITICAL")
elif warning_alerts:
    col1.metric("System Status", "WARNING")
else:
    col1.metric("System Status", "NORMAL")

col2.metric("Critical Alerts", len(critical_alerts))
col3.metric("Warning Alerts", len(warning_alerts))


#Aircraft telemetry------------------------
st.subheader("Aircraft Telemetry")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Altitude",
    f"{data['altitude_ft']:,} ft"
)

col2.metric(
    "Airspeed",
    f"{data['airspeed_kt']} kt"
)

col3.metric(
    "Vertical Speed",
    f"{data['vertical_speed_fpm']} ft/min"
)

col4.metric(
    "Wind Speed",
    f"{data['wind_kt']} kt"
)

col5, col6, col7 = st.columns(3)

col5.metric(
    "Battery Temperature",
    f"{data['battery_temp_c']} °C"
)

col6.metric(
    "Battery Charge",
    f"{data['battery_pct']}%"
)

col7.metric(
    "Motor Temperature",
    f"{data['motor_temp_c']} °C"
)

st.write(
    f"**Flight Phase:** {data['flight_phase'].title()}"
)

st.write(
    f"**Propulsion Status:** {data['motor_status'].title()}"
)

#Visualize telemetry----------------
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

fig = px.bar(
    temperature_data,
    x="Component",
    y="Temperature (°C)",
    title="Simulated Component Temperatures",
    text="Temperature (°C)"
)

fig.update_layout(
    yaxis_title="Temperature (°C)",
    xaxis_title="Aircraft Component"
)

st.plotly_chart(fig, use_container_width=True)


# Monitoring alerts
st.subheader("Monitoring Alerts")

if critical_alerts:
    for alert in critical_alerts:
        st.error(
            f"CRITICAL — {alert['type']}: {alert['message']}"
        )

if warning_alerts:
    for alert in warning_alerts:
        st.warning(
            f"WARNING — {alert['type']}: {alert['message']}"
        )

if not alerts:
    st.success(
        "No abnormalities detected by the current demonstration monitoring rules."
    )


#AI powered flight assessing
st.divider()

st.subheader("AAM FlightAssist AI Assessment")

st.write(
    "Use the AI assistant to interpret the simulated telemetry "
    "and monitoring alerts, explain potential implications, "
    "and identify appropriate verification steps."
)

if st.button(
    "Analyze Flight Conditions with AI",
    type="primary",
    use_container_width=True
):

    with st.spinner("Flight Assist AI is analyzing the telemetry..."):

        try:
            result = generate_flight_assessment(
                data,
                alerts
            )

            st.session_state.assessment = result

        except Exception as error:
            st.error(f"AI assessment failed: {error}")


# Display assessment if one exists
if st.session_state.assessment:

    st.markdown("### AI-Generated Assessment")

    st.markdown(st.session_state.assessment)


#Footer
st.divider()

st.caption(
    "AAM FlightAssist AI | Advanced Air Mobility Hackathon "
    "| Simulated Demonstration"
)
