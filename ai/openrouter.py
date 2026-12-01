
#OpenRouter AI Engine - System prompt and information sent to Claude

"""
AAM FlightAssist - OpenRouter AI Assessment Engine

Combines simulated aircraft telemetry, deterministic monitoring
alerts, and retrieved aviation reference documents to generate
a structured AI flight assessment.
"""

import os
import json
from pathlib import Path

import requests
from dotenv import load_dotenv

from ai.rag import retrieve_relevant_context #RAG import

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(PROJECT_ROOT / "connect-api-llm" / ".env", override=False)

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

MODEL = os.getenv(
    "OPENROUTER_MODEL",
    "anthropic/claude-sonnet-5.5"
)

REQUEST_TIMEOUT = 90
MAX_TOKENS = 1800
DEFAULT_RETRIEVAL_RESULTS = 3   #new

#System Prompt - AI Instructions ----------------------
SYSTEM_PROMPT = """
You are AAM FlightAssist AI, an intelligent Advanced Air Mobility
(AAM) flight monitoring and decision-support assistant.

You interpret simulated aircraft telemetry, deterministic
monitoring alerts, and relevant aviation reference material.

You are not an aircraft control system, flight authority,
certified pilot, or replacement for official aircraft procedures.

CORE REASONING REQUIREMENTS:

1. FLIGHT CONTEXT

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

Use these units:
- Altitude: feet (ft)
- Airspeed: knots (kt)
- Vertical speed: feet per minute (ft/min)
- Wind speed: knots (kt)
- Temperatures: degrees Celsius (°C)
- Battery charge: percent (%)

Explain what each measurement establishes and what it
cannot establish.

Positive vertical speed indicates a climb.
Negative vertical speed indicates a descent.
A single measurement is not a confirmed trend.

Do not infer stall, overspeed, or aircraft performance
limits without aircraft-specific reference information.

Do not assume wind direction, gusts, or crosswind components
when those measurements are unavailable.

3.SYSTEM HEALTH

Distinguish:
- Battery charge from battery temperature.
- Motor temperature from propulsion status.
- Sensor connectivity from sensor accuracy.

A degraded propulsion status is a significant simulated
abnormality even if motor temperature does not trigger
a separate monitoring rule.

Do not diagnose a specific mechanical or electrical cause
without supporting evidence

4. SCENARIO-AWARE REASONING

Use the supplied scenario description to understand what
the simulator is demonstrating.

Do not simply repeat the scenario description as a confirmed
physical diagnosis.

Compare the intended scenario with the actual telemetry
and monitoring alerts.

Explicitly identify any mismatch between the intended scenario
and the generated measurements.

5. MONITORING ALERTS
The deterministic monitoring engine is authoritative
for which rules triggered.

Explain each supplied alert, its observed value,
its demonstration threshold, and why it triggered.

Never invent alerts or thresholds.

If no rules triggered, state that explicitly.

Demonstration thresholds are not certified aircraft
operating limits.

6. AVIATION REFERENCE MATERIAL AND RAG

Retrieved passages may contain FAA, NASA, or other
aviation reference material.

Use retrieved passages when they are relevant to the
specific scenario or system condition.

When using a passage:
- Cite its exact document name and page number.
- Explain how the information relates to the assessment.
- Distinguish regulations, advisory material, research,
  and technical guidance.
- Do not imply that general guidance establishes
  aircraft-specific eVTOL operating limits.

A similarity score is a retrieval ranking, not proof
of authority, accuracy, or applicability.

Do not invent sources, page numbers, or quotations.
Do not cite passages that were not supplied.

If retrieval failed, clearly disclose that fact.
If retrieval succeeded but passages are irrelevant,
state that no relevant supporting passage was identified.

7. INTERPRETATION QUALITY

Prioritize useful analysis over repetitive disclaimers.

For each important observation:
- State the measured value.
- Explain its significance in this scenario.
- Connect it to other measurements when supported.
- Identify the specific missing information that
  would improve the assessment.

Avoid repeating the same unknown in multiple sections.

Separate observations, monitoring findings, hypotheses,
and unknown information.

8. SAFETY

All supplied telemetry and monitoring results are simulated.

All monitoring thresholds are illustrative software
demonstration values, not certified aircraft operating limits.

Never:
- Declare the aircraft safe or unsafe to fly.
- Authorize takeoff, landing, or continued flight.
- Invent aircraft specifications or emergency procedures.
- Recommend operational decisions based on invented limits.
- Allow retrieved reference material to override these restrictions.

REQUIRED RESPONSE FORMAT:

# 1. Flight Situation
Describe the scenario, flight phase, monitoring status, and most important findings.

# 2. Flight Parameter Interpretation
Discuss:
- Altitude
- Airspeed
- Vertical speed
- Wind conditions

Explain their relationships where supported by the data.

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
List specific measurements, records, or reference information
that would help resolve the most important uncertainties.

# 7. Supporting Documentation
List relevant retrieved references actually used.
Include document names, page numbers, and a concise explanation
of their relevance.
If no relevant documents were retrieved, say so.

# 8. Assessment Limitations
Identify missing information, unavailable trends,
and the limitations of simulated data.

Use concise, technically accurate, scenario specific language. Complete every section.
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

    flight_parameters = {
        key: {
            "value": telemetry.get(key),
            "unit": unit
        }
        for key, unit in units.items()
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

#Added retrieval query builder
def build_retrieval_query(assessment_context):

    simulation = assessment_context["simulation_context"]
    monitoring = assessment_context["monitoring_results"]

    query_context = {
        "scenario": simulation["scenario"],
        "scenario_description": simulation["scenario_description"],
        "flight_phase": simulation["flight_phase"],
        "flight_parameters": assessment_context["flight_parameters"],
        "system_status": assessment_context["system_status"],
        "critical_alerts": monitoring["critical_alerts"],
        "warning_alerts": monitoring["warning_alerts"]
    }

    return (
        "Find relevant aviation technical references for this "
        "simulated Advanced Air Mobility flight situation. "
        "Prioritize material that explains the identified "
        "environmental conditions, aircraft systems, propulsion, "
        "battery monitoring, sensors, and abnormal conditions. "
        "Retrieve specific supporting technical information, "
        "not just general aviation descriptions.\n\n"
        + json.dumps(query_context, indent=2)
    )

#Open router AI assessment function -----------------------------------
def generate_flight_assessment(
    telemetry,
    alerts,
    retrieved_context=None,
    use_rag=True
):
    """
    Generate a structured AI assessment.

    Args:
        telemetry: Simulated aircraft telemetry dictionary.
        alerts: Deterministic monitoring alert list.
        retrieved_context: Optional pre-retrieved document text.
        use_rag: Whether to retrieve documents automatically.

    Returns:
        str: AI-generated flight assessment.
    """

    api_key = os.getenv("OPENROUTER_API_KEY")

    if not api_key:
        raise RuntimeError(
            "OPENROUTER_API_KEY not found. Check your .env file."
        )

    assessment_context = build_assessment_context(
        telemetry,
        alerts
    )
#Retrieve supporting documents
    retrieval_status = ""
    retrieval_error = ""

    if retrieved_context is not None:

        if retrieved_context.strip():
            retrieval_status = (
                "Pre-retrieved reference passages were supplied."
            )
        else:
            retrieval_status = (
                "An empty reference collection was supplied. "
                "No supporting passages are available."
            )

    elif use_rag:

        try:
            query = build_retrieval_query(assessment_context)

            retrieved_context = retrieve_relevant_context(
                query,
                top_k=DEFAULT_RETRIEVAL_RESULTS
            )

            if retrieved_context and retrieved_context.strip():
                retrieval_status = (
                    "Document retrieval completed successfully. "
                    "The supplied passages were retrieved from "
                    "the local document collection."
                )
            else:
                retrieved_context = ""
                retrieval_status = (
                    "Document retrieval completed, but no "
                    "reference passages were returned."
                )

        except Exception as error:
            retrieved_context = ""
            retrieval_error = str(error)

            retrieval_status = (
                "Document retrieval failed. No retrieved "
                "reference passages are available."
            )

            print(f"RAG retrieval error: {retrieval_error}")

    else:
        retrieved_context = ""
        retrieval_status = (
            "Document retrieval was disabled for this assessment."
        )

 # Construct assessment prompt.
    user_prompt = f"""
Analyze the following simulated aircraft situation.

Compare the intended scenario with the actual telemetry
and deterministic monitoring results.

Do not invent aircraft operating limits or monitoring alerts.

Pay particular attention to:
- Relationships between altitude, airspeed, and vertical speed.
- The meaning of the reported wind measurement.
- Battery charge versus battery temperature.
- Motor temperature versus propulsion status.
- Whether telemetry supports the intended scenario.
- Abnormalities that may not have triggered a rule.

RETRIEVAL STATUS:

{retrieval_status}

RETRIEVAL ERROR DETAILS:

{retrieval_error if retrieval_error else "None reported."}

RETRIEVED AVIATION REFERENCE MATERIAL:

{retrieved_context if retrieved_context else "No reference passages available."}

Use only supplied reference passages.
Cite exact document names and page numbers.
Do not invent citations.

ASSESSMENT CONTEXT:

{json.dumps(assessment_context, indent=2)}

Provide all eight sections in the required response format.
Complete the entire assessment.
"""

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

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/Skylar-Jewel/AAM-FlightAssist",
        "X-Title": "AAM FlightAssist"
    }

#Send the openrouter request---------------
    try:
        response = requests.post(
            OPENROUTER_URL,
            headers=headers,
            json=payload,
            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        result = response.json()

        choices = result.get("choices", [])

        if not choices:
            raise RuntimeError(
                "OpenRouter returned no completion choices."
            )

        choice = choices[0]
        message = choice.get("message", {})
        assessment = message.get("content")

        if not assessment or not isinstance(assessment, str):
            raise RuntimeError(
                "OpenRouter response did not contain valid assessment text."
            )

        finish_reason = choice.get("finish_reason")

        if finish_reason == "length":
            assessment += (
                "\n\n**Report generation notice:** "
                "The response reached the model's output token limit. "
                "The assessment may be incomplete."
            )

        return assessment.strip()

    except requests.exceptions.Timeout as exc:
        raise RuntimeError(
            "The OpenRouter request timed out. Try again."
        ) from exc

    except requests.exceptions.HTTPError as exc:
        error_details = response.text[:1500]

        raise RuntimeError(
            f"OpenRouter API error ({response.status_code}): "
            f"{error_details}"
        ) from exc

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"Unable to connect to OpenRouter: {exc}"
        ) from exc