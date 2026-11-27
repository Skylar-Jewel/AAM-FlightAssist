import streamlit as st
import pandas as pd
import plotly.express as px

from monitoring.rules_engine import evaluate_telemetry
from simulation.telemetry_generator import generate_telemetry

st.set_page_config(
    page_title="AAM Assist AI",
    layout="wide"
)

st.title("AAM Assist AI")
st.caption("AI-Powered AAM Flight Decision Support")

#Initialize simulated aircraft measurements
if "battery_temp" not in st.session_state:
    st.session_state.battery_temp = 38

if "battery" not in st.session_state:
    st.session_state.battery = 85

if "wind" not in st.session_state:
    st.session_state.wind = 12

if "motor_temp" not in st.session_state:
    st.session_state.motor_temp = 65

#Scenario controls
st.sidebar.header("Simulation Controls")

if st.sidebar.button("Normal Flight"):
    st.session_state.battery_temp = 38
    st.session_state.battery = 85
    st.session_state.wind = 12
    st.session_state.motor_temp = 65

if st.sidebar.button("Battery Overheating"):
    st.session_state.battery_temp = 58

if st.sidebar.button("Weather Deterioration"):
    st.session_state.wind = 28

if st.sidebar.button("Multiple Abnormalities"):
    st.session_state.battery_temp = 58
    st.session_state.wind = 28
    st.session_state.motor_temp = 90

#Current aircraft measurements
st.subheader("Aircraft Telemetry")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Battery Temperature",
            f"{st.session_state.battery_temp} °C")

col2.metric("Battery Charge",
            f"{st.session_state.battery}%")

col3.metric("Wind Speed",
            f"{st.session_state.wind} kts")

col4.metric("Motor Temperature",
            f"{st.session_state.motor_temp} °C")

#Basic monitoring rules
data = {
    "battery_temp": st.session_state.battery_temp,
    "wind": st.session_state.wind,
    "motor_temp": st.session_state.motor_temp
}

alerts = evaluate_telemetry(data)

for alert in alerts:
    st.warning(alert["message"])

if not alerts:
    st.success("No abnormal conditions detected.")

telemetry = pd.DataFrame({
    "Parameter": [
        "Battery Temperature",
        "Battery Charge",
        "Wind Speed",
        "Motor Temperature"
    ],
    "Value": [
        st.session_state.battery_temp,
        st.session_state.battery,
        st.session_state.wind,
        st.session_state.motor_temp
    ]
})

fig = px.bar(
    telemetry,
    x="Parameter",
    y="Value",
    title="Current Aircraft Measurements"
)

st.plotly_chart(fig, use_container_width=True)




#Sidebar -
#Includes manual generation button, in later iterations we can introduce timed updates
st.sidebar.subheader("Aircraft Scenarios")

scenario = st.sidebar.selectbox(
    "Select scenario",
    [
        "normal",
        "battery_failure",
        "weather",
        "motor_failure",
        "sensor_failure",
        "combined"
    ]
)

if st.sidebar.button("Generate Telemetry"):
    data = generate_telemetry(scenario)

    st.session_state.battery_temp = data["battery_temp"]
    st.session_state.battery = data["battery"]
    st.session_state.wind = data["wind"]
    st.session_state.motor_temp = data["motor_temp"]
