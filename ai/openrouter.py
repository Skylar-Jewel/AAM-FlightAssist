
#
import os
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


def generate_flight_assessment(telemetry, alerts):
    """Generate an AI assessment of simulated flight telemetry."""

    api_key = os.getenv("OPENROUTER_API_KEY")

    if not api_key:
        raise RuntimeError(
            "OPENROUTER_API_KEY not found. Check your .env configuration."
        )

    system_prompt = """
You are AeroAssist AI, an aviation decision-support assistant
for Advanced Air Mobility operators.

Your role is to explain simulated aircraft telemetry and monitoring alerts.

Instructions:
- Treat all supplied telemetry as simulated demonstration data.
- Explain detected abnormalities in plain language.
- Explain why each alert matters.
- Prioritize critical abnormalities.
- Suggest appropriate verification steps.
- Never claim an aircraft is safe to fly.
- Never authorize takeoff, landing, or continued flight.
- Never invent aircraft operating limits or emergency procedures.
- Do not replace pilot judgment or official aircraft documentation.

Structure your response using:
1. Overall situation
2. Detected abnormalities
3. Why they matter
4. Suggested verification steps
5. Important limitations
"""

    user_prompt = f"""
Review this simulated aircraft telemetry:

TELEMETRY:
{telemetry}

DETERMINISTIC MONITORING ALERTS:
{alerts}

Provide an operationally clear assessment.
"""

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.2,
        "max_tokens": 800
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://aeroassist-ai.app",
        "X-Title": "AeroAssist AI"
    }

    try:
        response = requests.post(
            OPENROUTER_URL,
            headers=headers,
            json=payload,
            timeout=60
        )

        response.raise_for_status()

        result = response.json()

        return result["choices"][0]["message"]["content"]

    except requests.exceptions.Timeout:
        raise RuntimeError("OpenRouter request timed out.")

    except requests.exceptions.HTTPError as exc:
        status = (
            exc.response.status_code
            if exc.response is not None
            else "unknown"
        )
        raise RuntimeError(
            f"OpenRouter HTTP error {status}. "
            "Check API key, model availability, and credits."
        )

    except (KeyError, IndexError, ValueError):
        raise RuntimeError("Unexpected response received from OpenRouter.")
