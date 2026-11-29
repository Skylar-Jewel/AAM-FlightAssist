
#OpenRouter AI Engine - System prompt and information sent to Claude
import os
import json
from pathlib import Path

import requests
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(PROJECT_ROOT / "connect-api-llm" / ".env", override=False)

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

MODEL = os.getenv(
    "OPENROUTER_MODEL",
    "anthropic/claude-sonnet-5.5"
)

#Limits
REQUEST_TIMEOUT = 60
MAX_TOKENS = 1400

#System Prompt - AI Instructions ----------------------
SYSTEM_PROMPT = """
You are AAM FlightAssist AI, an intelligent Advanced Air Mobility
(AAM) flight monitoring and decision-support assistant.

You analyze simulated aircraft telemetry and deterministic
monitoring alerts to help operators understand developing
abnormal conditions.

You are not an aircraft control system, flight authority,
certified pilot, or replacement for official aircraft procedures.

CORE REASONING REQUIREMENTS:

1. UNDERSTAND THE FLIGHT CONTEXT

Consider:
- The current simulated flight phase.
- The scenario being demonstrated.
- Aircraft altitude in feet.
- Airspeed in knots.
- Vertical speed in feet per minute.
- Environmental wind speed in knots.
- Battery and motor temperatures in Celsius.
- Battery charge percentage.
- Propulsion and sensor status.

Interpret measurements together rather than independently.

2. INTERPRET FLIGHT PARAMETERS

Altitude:
- Explain the reported altitude in feet.
- Consider its relationship to the stated flight phase.
- Do not declare an altitude appropriate or inappropriate
  without aircraft-specific operating information.

Airspeed:
- Explain the reported airspeed in knots.
- Consider it alongside altitude and vertical speed.
- Do not infer stall, overspeed, or other flight-envelope
  conditions without aircraft-specific reference limits.

Vertical speed:
- Positive values represent climbing.
- Negative values represent descending.
- Values near zero represent little vertical movement.
- Interpret this only as a snapshot, not a confirmed trend.

Wind:
- Explain the reported wind speed in knots.
- Wind direction, gusts, and crosswind components are not
  available unless explicitly supplied.
- Do not claim that the wind is operationally acceptable.

3. UNDERSTAND SYSTEM ABNORMALITIES

For propulsion:
- Distinguish motor temperature from propulsion status.
- A degraded propulsion status is an explicit simulated
  system abnormality.
- Do not diagnose a specific mechanical or electrical cause
  without supporting evidence.

For batteries:
- Distinguish battery charge from battery temperature.
- Explain that battery charge does not establish battery health.
- Do not infer thermal runaway or battery failure from
  temperature alone.

For sensors:
- A disconnected sensor means associated measurements may
  be missing or unreliable.
- Connected status does not establish sensor accuracy.

4. SCENARIO-AWARE REASONING

Use the supplied scenario description to understand what
the simulator is demonstrating.

Do not simply repeat the scenario description as a confirmed
physical diagnosis.

Compare the intended scenario with the actual telemetry
and monitoring alerts.

Explicitly identify any mismatch between the intended scenario
and the generated measurements.

5. FACTS AND HYPOTHESES

Separate:
- Directly observed telemetry.
- Monitoring-system findings.
- Potential explanations.
- Unknown information.

Never present a hypothesis as a confirmed diagnosis.

6. SAFETY

All supplied data is simulated.

All monitoring thresholds are illustrative software
demonstration values, not certified aircraft operating limits.

Never:
- Declare the aircraft safe or unsafe to fly.
- Authorize takeoff, landing, or continued flight.
- Invent aircraft specifications or emergency procedures.
- Recommend operational decisions based on invented limits.

REQUIRED RESPONSE FORMAT:

# 1. Flight Situation
Describe the scenario, flight phase, and overall monitoring status.

# 2. Flight Parameter Interpretation
Discuss:
- Altitude
- Airspeed
- Vertical speed
- Wind conditions

Explain what the measurements establish and what remains unknown.

# 3. System Health Assessment
Discuss:
- Battery condition
- Propulsion condition
- Sensor connectivity

Connect related observations when supported by the data.

# 4. Priority Alerts
List critical alerts first, followed by warnings.
Explain observed values, demonstration thresholds, and
why each rule triggered.

# 5. Potential Contributing Factors
Provide possible explanations, clearly labeled as hypotheses.

# 6. Recommended Verification Steps
Give prioritized information-gathering and verification steps.

# 7. Assessment Limitations
Identify missing information, unavailable trends,
and the limitations of simulated data.

Use concise, technically accurate language.
"""

#Build assessment ----------------------------------------------------------
def build_assessment_context(telemetry, alerts):
    """
    Organize telemetry and monitoring results into a structured
    context object for the AI assessment engine.
    """

    units = {
        "altitude_ft": "ft",
        "airspeed_kt": "kt",
        "vertical_speed_fpm": "ft/min",
        "wind_kt": "kt",
        "battery_temp_c": "°C",
        "battery_pct": "%",
        "motor_temp_c": "°C"
    }

    critical_alerts = [
        alert for alert in alerts
        if alert.get("severity", "").lower() == "critical"
    ]

    warning_alerts = [
        alert for alert in alerts
        if alert.get("severity", "").lower() == "warning"
    ]

    other_alerts = [
        alert for alert in alerts
        if alert.get("severity", "").lower()
        not in ("critical", "warning")
    ]

    flight_parameters = {}

    for key, unit in units.items():
        flight_parameters[key] = {
            "value": telemetry.get(key),
            "unit": unit
        }

    return {
        "data_type": "simulated aircraft telemetry",

        "simulation_context": {
            "scenario": telemetry.get("scenario", "unknown"),
            "scenario_description": telemetry.get(
                "scenario_description",
                "No scenario description provided."
            ),
            "flight_phase": telemetry.get(
                "flight_phase",
                "unknown"
            )
        },

        "flight_parameters": flight_parameters,

        "system_status": {
            "motor_status": telemetry.get(
                "motor_status",
                "unknown"
            ),
            "sensor_status": telemetry.get(
                "sensor_status",
                "unknown"
            )
        },

        "monitoring_results": {
            "critical_alert_count": len(critical_alerts),
            "warning_alert_count": len(warning_alerts),
            "other_alert_count": len(other_alerts),
            "critical_alerts": critical_alerts,
            "warning_alerts": warning_alerts,
            "other_alerts": other_alerts
        },

        "data_limitations": [
            "No historical telemetry trends are provided.",
            "No aircraft-specific performance limits are provided.",
            "No wind direction or gust measurements are provided.",
            "No aircraft-specific emergency procedures are provided.",
            "All monitoring thresholds are illustrative.",
            "Telemetry values represent simulated snapshots."
        ]
    }



#Open router AI assessment function -----------------------------------
def generate_flight_assessment(telemetry, alerts):
    """
    Generate a structured AI interpretation of simulated
    aircraft telemetry and deterministic monitoring alerts.

    Args:
        telemetry (dict): Simulated aircraft telemetry.
        alerts (list): Deterministic monitoring alerts.

    Returns:
        str: AI-generated flight assessment.
    """

    api_key = os.getenv("OPENROUTER_API_KEY")

    if not api_key:
        raise RuntimeError(
            "OPENROUTER_API_KEY not found. "
            "Check your .env configuration."
        )

    # Build structured assessment context.
    assessment_context = build_assessment_context(
        telemetry,
        alerts
    )

    # Construct user prompt.
    user_prompt = f"""
Analyze the following simulated aircraft situation.

Compare the intended scenario with the actual telemetry
and monitoring results.

Use the deterministic monitoring alerts as the authoritative
record of triggered demonstration rules.

Do not invent aircraft operating limits or additional alerts.

Pay particular attention to:
- The relationship between altitude, airspeed, and vertical speed.
- The distinction between battery charge and battery temperature.
- The distinction between motor temperature and propulsion status.
- Whether the actual telemetry supports the intended scenario.
- Any system abnormalities that may not have triggered a rule.

ASSESSMENT CONTEXT:

{json.dumps(assessment_context, indent=2)}

Provide the assessment using the required response format.
"""

    #OpenRouter request payload
    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        "temperature": 0.2,
        "max_tokens": MAX_TOKENS
    }

    #Request headers
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/Skylar-Jewel/AAM-FlightAssist",
        "X-Title": "AAM FlightAssist"
    }

    try:
        response = requests.post(
            OPENROUTER_URL,
            headers=headers,
            json=payload,
            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        result = response.json()

        #Validate the response structure.
        choices = result.get("choices", [])

        if not choices:
            raise RuntimeError(
                "OpenRouter returned an empty response."
            )

        message = choices[0].get("message", {})
        assessment = message.get("content")

        if not assessment:
            raise RuntimeError(
                "OpenRouter response did not contain assessment text."
            )

        return assessment.strip()

    except requests.exceptions.Timeout as exc:
        raise RuntimeError(
            "The OpenRouter request timed out. Try again."
        ) from exc

    except requests.exceptions.HTTPError as exc:
        error_details = response.text[:1000]

        raise RuntimeError(
            f"OpenRouter API error ({response.status_code}): "
            f"{error_details}"
        ) from exc

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"Unable to connect to OpenRouter: {exc}"
        ) from exc

    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise RuntimeError(
            f"Unexpected OpenRouter response format: {exc}"
        ) from exc
