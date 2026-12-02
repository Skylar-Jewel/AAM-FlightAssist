import streamlit as st
import pandas as pd
import plotly.express as px
import time
from textwrap import dedent

from html import escape
import re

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
st.markdown("""
<div class="dashboard-header">
    <div class="dashboard-eyebrow">
        ADVANCED AIR MOBILITY | FLIGHT OPERATIONS CENTER
    </div>
    <div class="dashboard-title">
        ✈ AAM FlightAssist AI
    </div>
    <div class="dashboard-subtitle">
        Intelligent Flight Monitoring & Decision Support
    </div>
</div>

<div class="dashboard-disclaimer">
    <strong>DEMONSTRATION ENVIRONMENT</strong> — All aircraft
    measurements are simulated. This application does not provide
    certified aircraft operating limits or flight authorization.
</div>
""", unsafe_allow_html=True)

st.divider()


# Continuous Simulation State
if "simulation" not in st.session_state:
    st.session_state.simulation = initialize_simulation(mode="autonomous")

if "simulation_running" not in st.session_state:
    st.session_state.simulation_running = False

if "automatic_telemetry_stopped" not in st.session_state:
    st.session_state.automatic_telemetry_stopped = False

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

# Initialize real-world elapsed-time tracking.
if "simulation_elapsed_seconds" not in st.session_state:
    st.session_state.simulation_elapsed_seconds = 0.0

if "simulation_started_at" not in st.session_state:
    st.session_state.simulation_started_at = None

if "simulation_last_tick_at" not in st.session_state:
    st.session_state.simulation_last_tick_at = None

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
        st.session_state.automatic_telemetry_stopped = False
        st.session_state.simulation_elapsed_seconds = 0.0
        st.session_state.simulation_started_at = None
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
        st.session_state.automatic_telemetry_stopped = False
        st.session_state.simulation_elapsed_seconds = 0.0
        st.session_state.simulation_started_at = None
        st.session_state.telemetry_history = []

    st.sidebar.caption(
        "The simulator will progress through its predefined flight scenarios."
    )

    if st.session_state.simulation_running:
        if st.sidebar.button(
            "Pause Automatic Telemetry",
            use_container_width=True,
            key="pause_automatic_telemetry",
        ):
            if st.session_state.simulation_started_at is not None:
                st.session_state.simulation_elapsed_seconds += (
                    time.monotonic()
                    - st.session_state.simulation_started_at
                )

            st.session_state.simulation_started_at = None
            st.session_state.simulation_running = False
            st.session_state.automatic_telemetry_stopped = True
            st.rerun()
    else:
        start_button_label = (
            "Resume Automatic Telemetry"
            if st.session_state.automatic_telemetry_stopped
            else "Start Automatic Telemetry"
        )
        if st.sidebar.button(
            start_button_label,
            type="primary",
            use_container_width=True,
        ):
            st.session_state.simulation_started_at = time.monotonic()
            st.session_state.simulation_running = True
            st.session_state.automatic_telemetry_stopped = False
            st.rerun()


#Reset telemetry but don't bypass AI report cooldown
if st.sidebar.button(
    "Reset Telemetry",
    use_container_width=True,
    key="reset_telemetry",
):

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
    st.session_state.automatic_telemetry_stopped = False
    st.session_state.simulation_elapsed_seconds = 0.0
    st.session_state.simulation_started_at = None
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
/* ==========================================
   AAM FLIGHTASSIST — MINIMALIST DARK THEME
   ========================================== */

:root {
    --bg-main: #0B1220;
    --bg-card: #162235;
    --bg-card-hover: #1D3048;
    --bg-sidebar: #101B2B;
    --border: #2A3B52;
    --accent: #00A6FF;
    --accent-hover: #0088D1;
    --text-primary: #E6EDF7;
    --text-secondary: #A9B8CA;
    --text-muted: #74869D;
    --success: #22C55E;
    --warning: #F59E0B;
    --critical: #EF4444;
}

/* Main application background */

.stApp {
    background-color: var(--bg-main);
    color: var(--text-primary);
}

[data-testid="stHeader"] {
    background: transparent;
}

[data-testid="stMain"] {
    background-color: var(--bg-main);
}

/* Main content spacing */

.block-container {
    padding-top: 2.2rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}


/* Sidebar */

[data-testid="stSidebar"] {
    background-color: var(--bg-sidebar);
    border-right: 1px solid var(--border);
}

[data-testid="stSidebar"] > div:first-child {
    background-color: var(--bg-sidebar);
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: var(--text-primary);
}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label {
    color: var(--text-secondary);
}

/* Sidebar styling */

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h1,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3 {
    color: var(--text-primary);
    font-weight: 700;
    letter-spacing: -0.3px;
}

[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    color: var(--text-muted);
    font-size: 12px;
    line-height: 1.6;
}

/* Sidebar radio options */

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    color: var(--text-secondary);
    font-size: 13px;
}

/* Sidebar dropdown */

[data-testid="stSidebar"] [data-baseweb="select"] > div {
    background-color: #151C26;
    border: 1px solid #273344;
    border-radius: 8px;
    min-height: 42px;
}

[data-testid="stSidebar"] [data-baseweb="select"] > div:hover {
    border-color: #38BDF8;
}

/* Sidebar buttons */

[data-testid="stSidebar"] .stButton > button {
    min-height: 42px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 650;
    transition: all 0.2s ease;
}

[data-testid="stSidebar"] .stButton > button:not([kind="primary"]) {
    background-color: #17212E;
    border: 1px solid #273344;
}

[data-testid="stSidebar"] .stButton > button:not([kind="primary"]):hover {
    background-color: #20364C;
    border-color: #38BDF8;
}

/* Reset Telemetry button */
div[class*="st-key-reset_telemetry"] button {
    background-color: #DC2626 !important;
    border: 1px solid #DC2626 !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

div[class*="st-key-reset_telemetry"] button:hover {
    background-color: #991B1B !important;
    border-color: #991B1B !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

/* Pause Automatic Telemetry button */
div[class*="st-key-pause_automatic_telemetry"] button {
    background-color: #EAB308 !important;
    border: 1px solid #EAB308 !important;
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
}

div[class*="st-key-pause_automatic_telemetry"] button:hover {
    background-color: #CA8A04 !important;
    border-color: #CA8A04 !important;
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
}

/* Sidebar spacing */

[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 0.85rem;
}


/* Typography */

h1, h2, h3, h4 {
    color: var(--text-primary) !important;
    letter-spacing: -0.5px;
}

h1 {
    font-weight: 750 !important;
}

h2, h3 {
    font-weight: 650 !important;
}

p {
    color: var(--text-secondary);
}

small {
    color: var(--text-muted);
}

/* Section separators */

hr {
    border-color: var(--border) !important;
    opacity: 0.8;
    margin-top: 0.5rem !important;
    margin-bottom: 0.5rem !important;
}

/* Buttons */
.stButton > button {
    background-color: #172536;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    border: 1px solid var(--border);
    border-radius: 9px;
    font-weight: 600;
    transition: all 0.2s ease;
}

.stButton > button:hover {
    background-color: #20364C;
    border-color: var(--accent);
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

/* Primary buttons - Start Telemetry */
.stButton > button[kind="primary"] {
    background-color: #0EA5E9 !important;
    border: 1px solid #0EA5E9 !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    font-weight: 700;
}

.stButton > button[kind="primary"]:hover {
    background-color: #0284C7 !important;
    border-color: #38BDF8 !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

/* Input controls */

.stSelectbox div[data-baseweb="select"] > div,
.stRadio [role="radiogroup"] {
    border-color: var(--border);
}

[data-baseweb="select"] > div {
    background-color: var(--bg-card);
    border-color: var(--border);
}

/* Containers */

[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
}

/* Status cards */

.status-card {
    background-color: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px;
    min-height: 125px;
}

.status-label {
    color: var(--text-secondary);
    font-size: 12px;
    font-weight: 650;
    letter-spacing: 0.8px;
    margin-bottom: 12px;
}

.status-value {
    font-size: 27px;
    font-weight: 700;
    color: var(--text-primary);
}

.status-footer {
    color: var(--text-muted);
    font-size: 12px;
    margin-top: 8px;
}

/* Telemetry cards */

.telemetry-card {
    background: linear-gradient(145deg, #151C26, #111923);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px;
    min-height: 135px;
    transition: all 0.2s ease;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}

.telemetry-card:hover {
    border-color: #38BDF8;
    background: #1B2532;
    transform: translateY(-2px);
}

/* Telemetry cards with active alerts */

.telemetry-card.warning {
    background: linear-gradient(145deg, #2A2418, #1F1B15);
    border: 1px solid #F59E0B;
    box-shadow: 0 0 0 1px rgba(245, 158, 11, 0.12);
}

.telemetry-card.warning .telemetry-label,
.telemetry-card.warning .telemetry-value {
    color: #FBBF24;
}

.telemetry-card.critical {
    background: linear-gradient(145deg, #2B1B1E, #211619);
    border: 1px solid #EF4444;
    box-shadow: 0 0 0 1px rgba(239, 68, 68, 0.15);
}

.telemetry-card.critical .telemetry-label,
.telemetry-card.critical .telemetry-value {
    color: #F87171;
}

.telemetry-icon {
    font-size: 20px;
    margin-bottom: 12px;
    line-height: 1;
}

.telemetry-label {
    color: var(--text-secondary);
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1.1px;
    margin-bottom: 10px;
}

.telemetry-value {
    color: var(--text-primary);
    font-size: 30px;
    font-weight: 750;
    line-height: 1.2;
    letter-spacing: -0.5px;
    white-space: nowrap;
}

.telemetry-unit {
    color: var(--text-muted);
    font-size: 13px;
    font-weight: 500;
    letter-spacing: 0;
    margin-left: 3px;
}

/* Alert cards */

.alert-card {
    background: linear-gradient(145deg, #151C26, #111923);
    border-radius: 10px;
    padding: 18px 20px;
    margin-bottom: 12px;
    border: 1px solid var(--border);
    transition: border-color 0.2s ease;
}

.alert-card:hover {
    border-color: #3B526B;
}

.critical-card {
    border-left: 4px solid var(--critical);
    background: linear-gradient(100deg, #261719, #151C26 65%);
}

.warning-card {
    border-left: 4px solid var(--warning);
    background: linear-gradient(100deg, #292318, #151C26 65%);
}

.other-card {
    border-left: 4px solid var(--accent);
}

.alert-header {
    font-size: 12px;
    font-weight: 750;
    letter-spacing: 1px;
    margin-bottom: 10px;
}

.critical-label {
    color: var(--critical);
}

.warning-label {
    color: var(--warning);
}

.other-label {
    color: var(--accent);
}

.alert-type {
    color: var(--text-secondary);
    font-size: 12px;
    font-weight: 500;
    letter-spacing: 0;
    margin-left: 8px;
}

.alert-message {
    color: var(--text-primary);
    font-size: 14px;
    line-height: 1.6;
}

.no-alerts {
    background: linear-gradient(145deg, #14251E, #151C26);
    border: 1px solid #22543D;
    border-left: 4px solid var(--success);
    border-radius: 10px;
    padding: 22px;
    color: var(--success);
    text-align: center;
}

.no-alerts strong {
    font-size: 14px;
    letter-spacing: 0.8px;
}

.no-alerts span {
    display: block;
    margin-top: 8px;
    color: var(--text-secondary);
    font-size: 13px;
}

/* AI Flight Assessment */

.ai-intro-card {
    background: linear-gradient(145deg, #172536, #151C26);
    border: 1px solid #273344;
    border-left: 4px solid #38BDF8;
    border-radius: 12px;
    padding: 22px;
    margin: 12px 0;
}

.ai-intro-title {
    color: #E6EDF7;
    font-size: 19px;
    font-weight: 750;
    margin-bottom: 10px;
}

.ai-intro-description {
    color: #94A3B8;
    font-size: 14px;
    line-height: 1.7;
}

.ai-disclaimer {
    background: #101720;
    border: 1px solid #273344;
    border-radius: 8px;
    padding: 12px 15px;
    margin-top: 16px;
    color: #94A3B8;
    font-size: 12px;
    line-height: 1.6;
}

.ai-result-heading {
    color: #38BDF8;
    font-size: 17px;
    font-weight: 700;
    margin-bottom: 8px;
}

.ai-history-heading {
    color: #E6EDF7;
    font-size: 14px;
    font-weight: 650;
}

/* Expanders */

[data-testid="stExpander"] {
    background-color: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 10px;
}

/* Notifications */

[data-testid="stAlert"] {
    border-radius: 10px;
}

/* Captions */

.stCaption {
    color: var(--text-muted);
}

/* Responsive adjustments */

@media (max-width: 768px) {
    .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
    }

    .telemetry-card {
    padding: 14px;
    min-height: 120px;
    }

    .telemetry-value {
        font-size: 24px;
    }
}

/* Dashboard header */
.dashboard-header {
    padding: 10px 0 22px 0;
}

.dashboard-eyebrow {
    color: #38BDF8;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2px;
    margin-bottom: 10px;
}

.dashboard-title {
    color: #E6EDF7;
    font-size: 34px;
    font-weight: 750;
    letter-spacing: -1px;
    line-height: 1.2;
    margin: 0;
}

.dashboard-subtitle {
    color: #94A3B8;
    font-size: 15px;
    margin-top: 9px;
}

.dashboard-disclaimer {
    background: #151C26;
    border: 1px solid #273344;
    border-left: 3px solid #38BDF8;
    border-radius: 6px;
    padding: 5px 12px;
    color: #94A3B8;
    font-size: 12px;
    line-height: 1.3;
    margin: 3px 0 5px 0;
}

/* Status overview cards */
.status-card {
    background: linear-gradient(145deg, #151C26, #111923);
    border: 1px solid #273344;
    border-radius: 12px;
    padding: 20px;
    min-height: 132px;
    transition: border-color 0.2s ease, transform 0.2s ease;
}

.status-card:hover {
    border-color: #38BDF8;
    transform: translateY(-2px);
}

.status-label {
    color: #94A3B8;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1.3px;
    margin-bottom: 13px;
}

.status-value {
    font-size: 27px;
    font-weight: 750;
    line-height: 1.2;
}

.status-footer {
    color: #64748B;
    font-size: 12px;
    margin-top: 12px;
}

.report-banner {
    background: linear-gradient(120deg, #132A40, #162235 70%);
    border: 1px solid #2A4965;
    border-left: 4px solid #00A6FF;
    border-radius: 14px;
    padding: 22px 24px;
    margin: 12px 0 16px 0;
}

.report-kicker {
    color: #00A6FF;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 1.8px;
}

.report-title {
    color: #E6EDF7;
    font-size: 25px;
    font-weight: 800;
    margin-top: 7px;
}

.report-subtitle {
    color: #94A3B8;
    font-size: 11px;
    letter-spacing: 1.2px;
    margin-top: 6px;
}

</style>
""", unsafe_allow_html=True)


#Helpers
def alert_severity(alert):
    """Return the alert's severity lowercased, tolerating missing keys."""
    return str(alert.get("severity", "")).strip().lower()

def telemetry_alert_severity(alerts, parameter):
    matching_alerts = [
        alert for alert in alerts
        if alert.get("parameter") == parameter
    ]

    if any(alert_severity(alert) == "critical" for alert in matching_alerts):
        return "critical"

    if any(alert_severity(alert) == "warning" for alert in matching_alerts):
        return "warning"

    return "normal"

def telemetry_card(column, icon, label, value, unit, severity="normal"):
    with column:
        st.markdown(f"""
        <div class="telemetry-card {severity}">
            <div class="telemetry-icon">{icon}</div>
            <div class="telemetry-label">{label}</div>
            <div class="telemetry-value">
                {value}
                <span class="telemetry-unit">{unit}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)


def render_alert_cards(alerts_to_show, css_class, label_class, label_text):
    if not alerts_to_show:
        return

    cards = []

    for alert in alerts_to_show:
        cards.append(f"""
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
        """)

    st.markdown("\n".join(cards), unsafe_allow_html=True)

def render_assessment_report(assessment, telemetry, alerts):
    scenario = str(
        telemetry.get("scenario", "unknown")
    ).replace("_", " ").title()

    phase = str(
        telemetry.get("flight_phase", "unknown")
    ).replace("_", " ").title()

    critical_count = sum(
        alert_severity(a) == "critical" for a in alerts
    )

    warning_count = sum(
        alert_severity(a) == "warning" for a in alerts
    )

    st.markdown("""
    <div class="report-banner">
        <div class="report-kicker">
            AAM FLIGHTASSIST / ENGINEERING REPORT
        </div>
        <div class="report-title">
            Flight Assessment
        </div>
        <div class="report-subtitle">
            SIMULATED DATA • DECISION SUPPORT ONLY
        </div>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Scenario", scenario)
    col2.metric("Flight Phase", phase)
    col3.metric("Critical Alerts", critical_count)
    col4.metric("Warnings", warning_count)

    with st.container(border=True):

        formatted_assessment = normalize_assessment_markdown(
            assessment
        )

        st.markdown(
            formatted_assessment,
            unsafe_allow_html=False,
        )


def request_assessment():
    """Button callback. Runs BEFORE the fragment reruns, so the fragment can
    skip advancing the simulation and the report uses the displayed tick."""
    st.session_state.assessment_requested = True

def normalize_assessment_markdown(assessment):
    """
    Normalize numbered uppercase section titles into Markdown headings.
    Prevents section titles from being interpreted as numbered lists.
    """

    assessment = assessment.strip()

    # Convert numbered uppercase section titles into H2 headings.
    assessment = re.sub(
        r"(?m)^\s*(\d{1,2})\.\s+([A-Z][A-Z0-9 &()/–—-]{2,})\s*$",
        lambda match: f"## {int(match.group(1)):02d}. {match.group(2).strip()}",
        assessment,
    )

    return assessment
# Live Dashboard
@st.fragment(
    run_every="250ms" if st.session_state.simulation_running else None
)
def live_dashboard():

    fragment_start = time.monotonic()

    # Ensure elapsed-time state exists before the dashboard uses it.
    if "simulation_elapsed_seconds" not in st.session_state:
        st.session_state.simulation_elapsed_seconds = 0.0

    if "simulation_started_at" not in st.session_state:
        st.session_state.simulation_started_at = (
            time.monotonic()
            if st.session_state.simulation_running
            else None
        )

    # TEMPORARY: Count live fragment executions
    if "live_fragment_runs" not in st.session_state:
        st.session_state.live_fragment_runs = 0

    st.session_state.live_fragment_runs += 1

    # Advance telemetry according to real elapsed time.
    if st.session_state.simulation_running:

        now = time.monotonic()
        last_tick = st.session_state.simulation_last_tick_at

        if (
            last_tick is None
            or st.session_state.assessment_requested
            or st.session_state.assessment_in_progress
        ):
            st.session_state.simulation_last_tick_at = now

        else:
            tick_interval = 0.25
            elapsed = now - last_tick
            ticks_due = int(elapsed / tick_interval)

            for _ in range(ticks_due):
                advance_simulation(st.session_state.simulation)

            if ticks_due > 0:
                st.session_state.simulation_last_tick_at = (
                    last_tick + ticks_due * tick_interval
                )

    else:
        st.session_state.simulation_last_tick_at = None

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
        "vertical_speed_fpm": data["vertical_speed_fpm"],
        "scenario": data["scenario"],
    }

    # Avoid duplicate history entries
    history = st.session_state.telemetry_history

    if not history or history[-1]["tick"] != history_entry["tick"]:
        history.append(history_entry)

    #Retain only the latest 300 readings
    if len(history) > 300:
        del history[:-300]

    elapsed_seconds = st.session_state.simulation_elapsed_seconds

    if (
        st.session_state.simulation_running
        and st.session_state.simulation_started_at is not None
    ):
        elapsed_seconds += (
            time.monotonic() - st.session_state.simulation_started_at
        )

    mode_label = st.session_state.telemetry_mode
    run_label = (
        "RUNNING" if st.session_state.simulation_running
        else "STOPPED" if mode_label == "Automatic"
        else "MANUAL SNAPSHOT"
    )
    st.caption(
        f"Mode: {mode_label} | Status: {run_label} "
        f"| Elapsed: {elapsed_seconds:.1f} seconds "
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

    # Main three-column dashboard layout
    left_col, center_col, right_col = st.columns(
        [1, 1.8, 1.2],
        gap="medium",
    )

    # Flight Situation Overview - left column
    with left_col:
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

        
        # Compact flight status panel
        
        st.html(f"""
        <div style="
            background: linear-gradient(145deg, #172536, #151C26);
            border: 1px solid #273344;
            border-left: 4px solid {status_color};
            border-radius: 12px;
            padding: 18px;
        ">
            <div style="
                color: #94A3B8;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 1px;
            ">
                SYSTEM STATUS
            </div>

            <div style="
                color: {status_color};
                font-size: 24px;
                font-weight: 750;
                margin: 8px 0 16px 0;
            ">
                {status_icon} {system_status}
            </div>

            <div style="
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 8px;
                min-height: 24px;
                border-top: 1px solid #273344;
                padding-top: 12px;
                margin-top: 8px;
            ">
                <span style="color: #94A3B8; font-size: 13px; line-height: 1; white-space: nowrap;">
                    Critical Alerts
                </span>
                <strong style="color: #EF4444; font-size: 16px; line-height: 1; flex-shrink: 0;">
                    {len(critical_alerts)}
                </strong>
            </div>

            <div style="
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 8px;
                min-height: 24px;
                border-top: 1px solid #273344;
                padding-top: 12px;
                margin-top: 12px;
            ">
                <span style="color: #94A3B8; font-size: 13px; line-height: 1; white-space: nowrap;">
                    Warning Alerts
                </span>
                <strong style="color: #F59E0B; font-size: 16px; line-height: 1; flex-shrink: 0;">
                    {len(warning_alerts)}
                </strong>
            </div>
        </div>
        """)


    # Monitoring Alerts - left column
    with left_col:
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
                <span>
                    No alerts were generated by the current demonstration monitoring rules.
                </span>
            </div>
            """, unsafe_allow_html=True)


    # Aircraft Telemetry - center column
    with center_col:
        st.subheader("Aircraft Telemetry")

        # Aircraft telemetry - two-column arrangement
        telemetry_col1, telemetry_col2 = st.columns(2)

        telemetry_card(
            telemetry_col1, "📏", "ALTITUDE",
            f"{data['altitude_ft']:,.0f}", "ft"
        )
        telemetry_card(
            telemetry_col2, "✈️", "AIRSPEED",
            data["airspeed_kt"], "kt"
        )

        telemetry_col1, telemetry_col2 = st.columns(2)

        telemetry_card(
            telemetry_col1, "↕️", "VERTICAL SPEED",
            f"{data['vertical_speed_fpm']:,.2f}", "ft/min"
        )
        telemetry_card(
            telemetry_col2, "💨", "WIND SPEED",
            data["wind_kt"], "kt", severity=telemetry_alert_severity(alerts, "wind_kt"),
        )

        telemetry_col1, telemetry_col2 = st.columns(2)

        telemetry_card(
            telemetry_col1, "🔋", "BATTERY TEMPERATURE",
            data["battery_temp_c"], "°C", severity=telemetry_alert_severity(alerts, "battery_temp_c"),
        )
        telemetry_card(
            telemetry_col2, "⚡", "BATTERY CHARGE",
            data["battery_pct"], "%", severity=telemetry_alert_severity(alerts, "battery_pct"),
        )

        telemetry_card(
            telemetry_col1, "🌡️", "MOTOR TEMPERATURE",
            data["motor_temp_c"], "°C", severity=telemetry_alert_severity(alerts, "motor_temp_c"),
        )

    

    # Temperature monitoring - right column
    with right_col:
        st.subheader("Temperature Monitoring")
        st.markdown(
            """<div style="
                font-size: 17px;
                font-weight: 600;
                line-height: 1.3;
                white-space: normal;
                overflow-wrap: break-word;
                margin-top: -10px;
                margin-bottom: 2px;
            ">Aircraft Component Temperatures</div>""",
            unsafe_allow_html=True,
        )

        temperature_data = pd.DataFrame({
            "Component": ["Battery", "Motor"],
            "Temperature (°C)": [data["battery_temp_c"], data["motor_temp_c"]],
        })

        battery_severity = telemetry_alert_severity(alerts, "battery_temp_c") 
        motor_severity = telemetry_alert_severity(alerts, "motor_temp_c")

        battery_color = ( "#EF4444" if battery_severity == "critical" else 
"#FACC15" if battery_severity == "warning" else "#00A6FF"
        )

        motor_color = ( "#EF4444" if motor_severity == "critical" else "#FACC15" 
if motor_severity == "warning" else "#22C55E"
        )

        fig = px.bar( temperature_data, x="Component", y="Temperature (°C)", 
color="Component", color_discrete_map={
            "Battery": battery_color, "Motor": motor_color,
        },
        text="Temperature (°C)", )

        fig.update_layout( template="plotly_dark", paper_bgcolor="#151C26", 
            plot_bgcolor="#151C26", font=dict(
                color="#E6EDF7",
                family="Arial",
                size=12,
            ),
            xaxis_title=None,
            yaxis_title="Temperature (°C)",
            showlegend=False,
            margin=dict(l=25, r=15, t=20, b=30),
            height=320,
          	width=None,
		autosize=True,
            bargap=0.25,
            hoverlabel=dict(
                bgcolor="#1B2532",
                bordercolor="#38BDF8",
                font=dict(color="#E6EDF7", size=13),
            ),
        )

        fig.update_traces(
            width=0.75,
            textposition="inside",
            insidetextanchor="middle",
            textangle=-90,
            texttemplate="%{y:.1f} °C",
            textfont=dict(
                color="#FFFFFF",
                size=19,
                family="Arial",
            ),
            marker_line_width=0,
            hovertemplate="<b>%{x}</b><br>Temperature: %{y:.1f} °C<extra></extra>",
        )

        fig.update_xaxes(
            showgrid=False,
            zeroline=False,
            tickfont=dict(color="#94A3B8", size=13),
            linecolor="#273344",
        )

        fig.update_yaxes(
            gridcolor="#273344",
            zeroline=False,
            tickfont=dict(color="#94A3B8", size=11),
            title_font=dict(color="#94A3B8", size=12),
            rangemode="tozero",
        )

        temperature_animation_css = """
        <style>
        @keyframes temperature-warning {
            0%, 100% { fill: #FACC15 !important; }
            50% { fill: #854D0E !important; }
        }

        @keyframes temperature-critical {
            0%, 100% { fill: #EF4444 !important; }
            50% { fill: #7F1D1D !important; }
        }

        """

        if battery_severity == "warning":
            temperature_animation_css += """
            .st-key-temperature_chart .barlayer path:nth-of-type(1) {
                animation: temperature-warning 0.8s infinite;
            }
            """
        elif battery_severity == "critical":
            temperature_animation_css += """
            .st-key-temperature_chart .barlayer path:nth-of-type(1) {
                animation: temperature-critical 0.8s infinite;
            }
            """

        if motor_severity == "warning":
            temperature_animation_css += """
            .st-key-temperature_chart .barlayer path:nth-of-type(2) {
                animation: temperature-warning 0.8s infinite;
            }
            """
        elif motor_severity == "critical":
            temperature_animation_css += """
            .st-key-temperature_chart .barlayer path:nth-of-type(2) {
                animation: temperature-critical 0.8s infinite;
            }
            """

        temperature_animation_css += "</style>"

        st.markdown(temperature_animation_css, unsafe_allow_html=True)

        with st.container(border=True):
            st.plotly_chart(
    	    fig,
                use_container_width=True, 
                key="temperature_chart",
    	    config={"responsive": True},
        	)
     

# Flight information
    with right_col:
        st.subheader("Flight Details")

        with st.container(border=True):
            info1, info2 = st.columns(2)

            with info1:
                st.caption("FLIGHT PHASE")
                st.write(f"**{data['flight_phase'].title()}**")

    with info2:
        st.caption("PROPULSION STATUS")

        if data["motor_status"] == "degraded":
            st.markdown(
                f"<span style='color: #EF4444; font-weight: 700;'>"
                f"{data['motor_status'].title()}</span>",
                unsafe_allow_html=True,
            )
        else:
            st.write(f"**{data['motor_status'].title()}**")

    st.divider()

    st.subheader("AI Flight Assessment")

    st.caption(
        "AI-powered interpretation of aircraft telemetry and monitoring alerts"
    )

    st.markdown("""
    <div class="ai-intro-card">
        <div class="ai-intro-title">
            ✈️ FlightAssist AI
        </div>
        <div class="ai-intro-description">
            Generate an AI assessment of the current simulated flight conditions.
            The assistant will interpret telemetry, review monitoring alerts,
            and identify potential areas requiring further verification.
        </div>
        <div class="ai-disclaimer">
            <strong>DECISION-SUPPORT ONLY</strong><br>
            This assessment is for demonstration purposes only.
            It does not provide flight authorization or certified
            aircraft operating guidance.
        </div>
    </div>
    """, unsafe_allow_html=True)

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
                    "telemetry": dict(data),
                    "alert_details": [dict(a) for a in alerts],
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


    #Assessment history------------------------------------------
    if (
        st.session_state.assessment
        and st.session_state.assessment_history
    ):
        st.divider()
        st.markdown("### Latest AI-Generated Assessment")

        st.caption(
            st.session_state.assessment_trigger_reason
            or "Assessment generated from current telemetry."
        )

        latest_report = st.session_state.assessment_history[-1]

        render_assessment_report(
            st.session_state.assessment,
            latest_report.get("telemetry", {}),
            latest_report.get("alert_details", []),
        )

        #Previous assessment history
        previous_reports = st.session_state.assessment_history[:-1]

        if previous_reports:
            with st.expander("Previous AI Assessments"):
                for index, report in enumerate(reversed(previous_reports)):
                    report_number = len(previous_reports) - index

                    st.markdown(f"**Report {report_number}**")

                    st.caption(
                        f"Tick: {report['tick']} | "
                        f"Scenario: "
                        f"{report['scenario'].replace('_', ' ').title()} | "
                        f"Active alerts: {report['alerts']}"
                    )

                    if report.get("trigger"):
                        st.caption(f"Trigger: {report['trigger']}")

                    render_assessment_report(
                        report["assessment"],
                        report.get("telemetry", {}),
                        report.get("alert_details", []),
                    )

                    st.divider()

    st.caption(
        "AAM FlightAssist AI | Advanced Air Mobility Hackathon "
        "| Simulated Demonstration"
    )


@st.fragment(
    run_every="1s" if st.session_state.simulation_running else None
)
def historical_telemetry_graphs():
    # Historical Telemetry Trends
    st.divider()
    st.subheader("Historical Telemetry Trends")
    st.caption(
        "Track aircraft measurements as the simulation progresses. "
        "Showing the most recent 300 readings."
    )

    history_df = pd.DataFrame(st.session_state.telemetry_history)

    if not history_df.empty:
        chart_left, chart_right = st.columns(2, gap="medium")

        with chart_left:
            # Battery and motor temperatures
            temp_fig = px.line(
                history_df,
                x="tick",
                y=["battery_temp_c", "motor_temp_c"],
                labels={
                    "tick": "Simulation Tick",
                    "value": "Temperature (°C)",
                    "variable": "Component",
                },
                color_discrete_map={
                    "battery_temp_c": "#38BDF8",
                    "motor_temp_c": "#F59E0B",
                },
                title="Temperature Trends",
            )
            temp_fig.update_traces(
                name="Battery",
                selector={"name": "battery_temp_c"},
            )
            temp_fig.update_traces(
                name="Motor",
                selector={"name": "motor_temp_c"},
            )
            temp_fig.update_layout(
                template="plotly_dark",
                height=320,
                margin=dict(l=10, r=10, t=50, b=45),
                legend_title_text="",
                legend=dict(
                    orientation="h",
                    yanchor="top",
                    y=-0.22,
                    xanchor="center",
                    x=0.5,
                ),
                yaxis=dict(
                    range=[0, 100],
                    dtick=10,
                    minor=dict(
                        tick0=0,
                        dtick=5,
                        showgrid=True,
                        gridcolor="rgba(148, 163, 184, 0.12)",
                    ),
                ),
            )
            st.plotly_chart(
                temp_fig,
                use_container_width=True,
                config={"displayModeBar": False},
            )

            # Aircraft altitude
            altitude_fig = px.line(
                history_df,
                x="tick",
                y="altitude_ft",
                labels={
                    "tick": "Simulation Tick",
                    "altitude_ft": "Altitude (ft)",
                },
                title="Altitude",
            )
            altitude_fig.update_traces(
                line=dict(color="#A78BFA", width=2)
            )
            altitude_fig.update_layout(
                template="plotly_dark",
                height=300,
                margin=dict(l=10, r=10, t=50, b=10),
                showlegend=False,
            )
            st.plotly_chart(
                altitude_fig,
                use_container_width=True,
                config={"displayModeBar": False},
            )

            # Battery charge
            battery_fig = px.line(
                history_df,
                x="tick",
                y="battery_pct",
                labels={
                    "tick": "Simulation Tick",
                    "battery_pct": "Battery Charge (%)",
                },
                title="Battery Charge",
            )
            battery_fig.update_traces(
                line=dict(color="#22C55E", width=2),
                fill="tozeroy",
                fillcolor="rgba(34, 197, 94, 0.16)",
            )
            battery_fig.update_layout(
                template="plotly_dark",
                height=300,
                margin=dict(l=10, r=10, t=50, b=10),
                showlegend=False,
                yaxis=dict(
                    range=[0, 100],
                    dtick=10,
                ),
            )
            st.plotly_chart(
                battery_fig,
                use_container_width=True,
                config={"displayModeBar": False},
            )

        with chart_right:
            # Airspeed and wind speed
            speed_fig = px.line(
                history_df,
                x="tick",
                y=["airspeed_kt", "wind_kt"],
                labels={
                    "tick": "Simulation Tick",
                    "value": "Speed (kt)",
                    "variable": "Measurement",
                },
                color_discrete_map={
                    "airspeed_kt": "#38BDF8",
                    "wind_kt": "#F59E0B",
                },
                title="Airspeed & Wind",
            )
            speed_fig.update_traces(
                name="Airspeed",
                selector={"name": "airspeed_kt"},
            )
            speed_fig.update_traces(
                name="Wind",
                selector={"name": "wind_kt"},
            )
            speed_fig.update_layout(
                template="plotly_dark",
                height=320,
                margin=dict(l=10, r=10, t=50, b=45),
                legend_title_text="",
                legend=dict(
                    orientation="h",
                    yanchor="top",
                    y=-0.22,
                    xanchor="center",
                    x=0.5,
                ),
                yaxis=dict(
                    rangemode="tozero",
                    dtick=10,
                    minor=dict(
                        tick0=0,
                        dtick=5,
                        showgrid=True,
                        gridcolor="rgba(148, 163, 184, 0.12)",
                    ),
                ),
            )
            st.plotly_chart(
                speed_fig,
                use_container_width=True,
                config={"displayModeBar": False},
            )

            # Vertical speed
            vertical_fig = px.line(
                history_df,
                x="tick",
                y="vertical_speed_fpm",
                labels={
                    "tick": "Simulation Tick",
                    "vertical_speed_fpm": "Vertical Speed (ft/min)",
                },
                title="Vertical Speed",
            )
            vertical_fig.update_traces(
                line=dict(color="#F472B6", width=2)
            )
            vertical_fig.update_layout(
                template="plotly_dark",
                height=300,
                margin=dict(l=10, r=10, t=50, b=10),
                showlegend=False,
                uirevision="vertical_speed",
                yaxis=dict(
                    range=[-50, 50],
                    dtick=10,
                    zeroline=True,
                    zerolinecolor="#64748B",
                    gridcolor="#273344",
                ),
            )
            st.plotly_chart(
                vertical_fig,
                use_container_width=True,
                config={"displayModeBar": False},
                key="vertical_speed_chart",
            )
    else:
        st.info("Telemetry history will appear once readings are available.")

live_dashboard()
historical_telemetry_graphs()
