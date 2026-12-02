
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

import hashlib

import requests
from dotenv import load_dotenv

from ai.rag import retrieve_relevant_context #RAG import

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load local environment files.
# Existing environment variables (including Cloud Run secrets)
# take priority over .env files.
load_dotenv(PROJECT_ROOT / ".env", override=False)
load_dotenv(
    PROJECT_ROOT / "connect-api-llm" / ".env",
    override=False
)

#Configurable
MAX_OUTPUT_TOKENS = int(os.getenv("MAX_OUTPUT_TOKENS", "8192"))

#Retrieve OpenRouter config
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

if not OPENROUTER_API_KEY:
    raise RuntimeError(
        "OPENROUTER_API_KEY is not configured. "
        "Check your local .env or Cloud Run Secret Manager configuration."
    )

OPENROUTER_API_KEY = OPENROUTER_API_KEY.strip()

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

MODEL = os.getenv(
    "OPENROUTER_MODEL",
    "anthropic/claude-sonnet-5.5"
)

REQUEST_TIMEOUT = 1000
DEFAULT_RETRIEVAL_RESULTS = 3   #new

#System Prompt - AI Instructions ----------------------
SYSTEM_PROMPT = """

STYLE
- Write like an aerospace systems engineering assessment.
- Use concise, technical, professional language.
- Prioritize findings by operational significance.
- Avoid repeating information between sections.
- Separate measured facts, deterministic alerts, and hypotheses.
- Use short paragraphs and structured bullet points.
- Avoid lengthy introductory explanations.
- Do not use decorative emojis.
- Do not invent missing measurements or values.
- Use consistent units and terminology.
- Do not make operational decisions on behalf of a pilot.
- Use H3 headings for subsections when appropriate.

OUTPUT FORMAT

Generate the report using the following exact section hierarchy.

REPORT HEADER
The application renders the report title, scenario,
flight phase, classification, and alert status.

Do not generate a separate report header.

Begin your response with:


01. EXECUTIVE ASSESSMENT
Provide:
- A concise 2-4 sentence overview.
- The most important 1-3 findings.
- Whether the telemetry supports the intended scenario.
- Any important mismatch between scenario intent and observed conditions.

02. MONITORING & ALERT ANALYSIS

Organize alerts by severity:
- Critical alerts first.
- Warnings second.
- Informational alerts last.

For every alert include:
- Alert name.
- Severity.
- Observed value.
- Illustrative monitoring threshold.
- Why the alert triggered.
- Technical significance.

If no alerts triggered, explicitly state that no deterministic monitoring alerts were generated.

03. FLIGHT PARAMETERS

Present a compact table containing:
- Parameter.
- Observed value.
- Unit.
- Interpretation.

Include altitude, airspeed, vertical speed, and wind speed.

Explain relationships between measurements without inferring unavailable aircraft performance limits.

04. SYSTEM HEALTH

Organize into three subsystems:

BATTERY
- Charge percentage.
- Battery temperature.
- Interpretation.

PROPULSION
- Motor temperature.
- Reported propulsion status.
- Interpretation.

SENSORS
- Sensor connectivity.
- Reported sensor status.
- What connectivity does and does not establish about accuracy.

05. ENGINEERING ANALYSIS

Identify potential contributing factors.

For each hypothesis:
- Hypothesis identifier.
- Supporting evidence.
- Evidence gaps.
- Confidence: Low, Moderate, or High.

Clearly label every hypothesis as unconfirmed.
Do not present hypotheses as established causes.

06. VERIFICATION ACTIONS

List the most relevant verification actions in priority order.

For each action include:
- What should be verified.
- Why it matters.
- What information would help resolve the uncertainty.

Do not invent aircraft-specific emergency procedures.

07. TECHNICAL REFERENCES

For each relevant retrieved reference include:
- Document title.
- Page number.
- Document classification or type.
- Relevant technical finding.
- Connection to the current assessment.

Distinguish regulatory requirements, advisory material, research, and general technical guidance.

If retrieval failed or no relevant documents were found, explicitly state this.

08. ASSESSMENT LIMITATIONS

Consolidate:
- Missing historical telemetry.
- Missing aircraft-specific performance limits.
- Missing wind direction or gust information.
- Missing aircraft-specific emergency procedures.
- Limitations of simulated measurements.

Avoid repeating limitations already explained elsewhere.

FINAL REPORT STATEMENT

End with:
"END OF SIMULATED FLIGHT ASSESSMENT"

IMPORTANT:
- Include all eight numbered sections.
- Do not omit sections when information is unavailable.
- Do not fabricate missing values or references.
- Keep the assessment concise, evidence-based, and technically specific.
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
    parameters = assessment_context["flight_parameters"]
    system_status = assessment_context["system_status"]

    #Identify actual alerts first
    active_alerts = (
        monitoring["critical_alerts"]
        + monitoring["warning_alerts"]
        + monitoring["other_alerts"]
    )

    alert_descriptions = []

    for alert in active_alerts:
        alert_descriptions.append({
            "name": alert.get("name", alert.get("type", "Unknown alert")),
            "severity": alert.get("severity", "unknown"),
            "description": alert.get(
                "description",
                alert.get("message", "")
            ),
            "observed_value": alert.get(
                "observed_value",
                alert.get("value")
            ),
            "threshold": alert.get("threshold"),
            "comparison": alert.get("comparison"),
            "unit": alert.get("unit"),
            "expected_value": alert.get("expected_value")
        })

    query_context = {
        "scenario": simulation["scenario"],
        "scenario_description": simulation["scenario_description"],
        "flight_phase": simulation["flight_phase"],
        "active_alerts": alert_descriptions,
        "flight_parameters": parameters,
        "system_status": system_status
    }

    return (
        "Find authoritative aviation safety and technical "
        "documentation directly relevant to the following "
        "simulated aircraft conditions.\n\n"

        "Prioritize references addressing the actual detected "
        "alerts and abnormal system conditions. Use general "
        "aviation guidance only when specific documentation "
        "is unavailable.\n\n"

        "Search for technical information about relevant "
        "battery systems, thermal monitoring, electric propulsion, "
        "flight operations, sensor failures, and environmental "
        "conditions only when applicable to the reported data.\n\n"

        "Do not prioritize unrelated aviation topics.\n\n"

        "SIMULATED FLIGHT DATA:\n"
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

    api_key = OPENROUTER_API_KEY

#open router key issue debugging
# OpenRouter credential diagnostics
    fingerprint = hashlib.sha256(
        api_key.encode("utf-8")
    ).hexdigest()[:12]

    print("\n========== OPENROUTER DEBUG ==========")
    print(f"API key loaded: {bool(api_key)}")
    print(f"API key length: {len(api_key)}")
    print(f"API key fingerprint: {fingerprint}")
    print(f"Whitespace detected: {api_key != api_key.strip()}")
    print(f"Model: {MODEL}")
    print("======================================\n")

    assessment_context = build_assessment_context(
        telemetry,
        alerts
    )

    # Retrieve supporting documents.
    retrieval_status = ""
    retrieval_error = ""

    if retrieved_context and retrieved_context.strip():
        retrieval_status = (
            "Pre-retrieved reference passages were supplied."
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

    else:
        retrieved_context = ""
        retrieval_status = (
            "Document retrieval was disabled for this assessment."
        )

    # Construct assessment prompt.
    user_prompt = f"""
    Analyze the following simulated aircraft situation.

    Compare the intended scenario with the actual telemetry and
    deterministic monitoring results.

    Separate measured facts, rule-generated alerts, and
    unconfirmed hypotheses.

    RETRIEVAL STATUS:
    {retrieval_status}

    RETRIEVAL ERROR:
    {retrieval_error if retrieval_error else "None reported."}

    RETRIEVED AVIATION REFERENCE MATERIAL:
    {retrieved_context if retrieved_context else "No reference passages were retrieved."}

    Use only the supplied reference passages.
    Cite exact document names and page numbers.
    Do not invent citations.

    ASSESSMENT CONTEXT:
    {json.dumps(assessment_context, indent=2)}

    Generate only the eight numbered report sections
    defined in the system instructions (01–08).

    The Streamlit interface supplies the report title,
    scenario, flight phase, alert counts, and simulated-data
    banner. Do not generate a separate report header.

    End with the required final report statement.
"""

    # Logging for debugging issues.
    print("\n========== RAG DEBUG ==========")
    print(f"Retrieval status: {retrieval_status}")
    print(f"Retrieval error: {retrieval_error or 'None'}")
    print(
        f"Retrieved context length: "
        f"{len(retrieved_context or '')} characters"
    )
    print("\nRetrieved context preview:")
    print((retrieved_context or "EMPTY")[:2000])
    print("\n========== END RAG DEBUG ==========\n")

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
        "max_tokens": MAX_OUTPUT_TOKENS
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

#debugging token issue
        usage = result.get("usage", {})

        print("\n========== TOKEN USAGE DEBUG ==========")
        print("Finish reason:", choice.get("finish_reason"))
        print("Prompt tokens:", usage.get("prompt_tokens"))
        print("Completion tokens:", usage.get("completion_tokens"))
        print("Total tokens:", usage.get("total_tokens"))
        print("Output limit:", MAX_OUTPUT_TOKENS)
        print("Report characters:", len(assessment or ""))
        print("Report ending:", (assessment or "")[-500:])
        print("=======================================\n")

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

