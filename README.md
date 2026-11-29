### AAM FlightAssist AI — Advanced Air Mobility Flight Assistant

AAM Flight Assist AI is an AI-powered flight monitoring and decision-support prototype for Advanced Air Mobility (AAM). It combines simulated aircraft telemetry, deterministic monitoring rules, and a large language model (LLM) to help operators interpret aircraft conditions and understand potential system abnormalities.

The project explores how AI can make complex flight-system information easier to interpret, particularly in scenarios involving abnormal weather, battery conditions, propulsion degradation, and sensor failures.

> **Disclaimer:** AAM FlightAssist AI is a demonstration prototype. It uses simulated telemetry and illustrative monitoring thresholds. It is not certified aviation software, an aircraft control system, or a replacement for pilot training, aircraft documentation, or approved operating procedures. It does not determine whether an aircraft is safe to fly.

## Current Features

- **Interactive flight dashboard:** Streamlit-based interface for viewing simulated aircraft telemetry and monitoring results.
- **Scenario-based simulation:** Generates telemetry for normal conditions and selected abnormal scenarios.
- **Deterministic monitoring engine:** Evaluates telemetry against configurable demonstration thresholds and produces structured alerts.
- **AI-powered assessment:** Uses Claude through the OpenRouter API to interpret telemetry and monitoring results.
- **Context-aware reasoning:** Provides the AI with flight phase, scenario description, aviation units, system status, monitoring alerts, and known data limitations.
- **Flight parameter interpretation:** Presents altitude in feet, airspeed and wind speed in knots, vertical speed in feet per minute, and system temperatures in degrees Celsius.
- **Visual monitoring:** Displays telemetry metrics, temperature comparisons, and system alerts through the dashboard.

## Project Structure

```text
AAM-FlightAssist/
│
├── ai/
│   ├── __init__.py
│   ├── openrouter.py
│   ├── gemini.py
│   └── rag.py
│
├── data/
│   └── weather.py
│
├── documents/
│
├── monitoring/
│   ├── __init__.py
│   ├── rules_engine.py
│   └── situation_assessment.py
│
├── simulation/
│   ├── __init__.py
│   └── telemetry_generator.py
│
├── connect-api-llm/
│   └── Separate API/LLM reference project (excluded from main Git repository)
│
├── .env.example
├── .gitignore
├── app.py
├── requirements.txt
├── test_openrouter.py
├── LICENSE
└── README.md
```

### Module Responsibilities

| Component | Responsibility |
|---|---|
| `app.py` | Main Streamlit dashboard and application interface |
| `simulation/telemetry_generator.py` | Generates simulated  telemetry and scenarios |
| `monitoring/rules_engine.py` | Evaluates telemetry against configured thresholds |
| `monitoring/situation_assessment.py` | Reserved for additional situation assessment functionality |
| `ai/openrouter.py` | Builds assessment context and communicates with Claude through OpenRouter |
| `ai/gemini.py` | Reserved for potential Google Gemini integration |
| `ai/rag.py` | Reserved for retrieval-augmented generation functionality |
| `data/weather.py` | Weather-related data functionality |
| `test_openrouter.py` | Tests the AI assessment pipeline |
| `requirements.txt` | Python dependencies |
| `.env.example` | Example environment-variable configuration |

Some modules are reserved for future development and are not yet integrated into the application.

## Simulation Scenarios

The current simulation supports the following scenarios:

| Scenario | Simulated Condition |
|---|---|
| `normal` | Baseline telemetry without intentionl abnormalities |
| `battery_failure` | Elevated battery temperature |
| `weather` | Increased simulated wind speed |
| `motor_failure` | Elevated motor temperature and degraded propulsion status |
| `sensor_failure` | Disconnected sensor status |
| `combined` | Multiple abnormalities involving battery temperature, wind, and propulsion temperature |

The scenarios are designed to demonstrate how the monitoring and AI assessment components respond to different conditions. They are not validated aircraft failure models.

## Telemetry Parameters and Units

| Parameter | Field | Unit |
|---|---|---|
| Altitude | `altitude_ft` | Feet (ft) |
| Airspeed | `airspeed_kt` | Knots (kt) |
| Vertical speed | `vertical_speed_fpm` | Feet per minute (ft/min) |
| Wind speed | `wind_kt` | Knots (kt) |
| Battery temperature | `battery_temp_c` | Degrees Celsius (°C) |
| Battery charge | `battery_pct` | Percent (%) |
| Motor temperature | `motor_temp_c` | Degrees Celsius (°C) |
| Propulsion status | `motor_status` | Status value |
| Sensor status | `sensor_status` | Status value |
| Flight phase | `flight_phase` | Scenario context |

The current telemetry values are generated for demonstration purposes. Aircraft-specific operating limits, historical trends, wind direction, gust measurements, and other typical operational information are not currently modeled.

## Monitoring Engine

The monitoring engine evaluates generated telemetry and returns structured alerts.

Current monitoring conditions include:

- Sensor disconnection.
- Elevated battery temperature.
- Increased wind speed.
- Elevated motor temperature.
- Low battery charge.
- Degraded propulsion status, where implemented in the monitoring rules.

Alerts contain structured information such as severity, parameter, observed value, threshold, comparison, unit, and explanatory message.

The thresholds are configurable demonstration values only. They must not be interpreted as certified aircraft limits.

## AI Assessment Engine

The AI assessment engine uses the OpenRouter API to communicate with Claude.

The `ai/openrouter.py` module:

1. Loads API configuration from environment variables.
2. Builds a structured assessment context from telemetry and monitoring alerts.
3. Separates critical alerts from warnings.
4. Includes scenario information, flight phase, system status, units, and data limitations.
5. Sends the context to Claude through the OpenRouter chat completions API.
6. Returns a structured natural-language assessment to the application.

The AI assessment is currently organized into seven sections:

1. Flight Situation
2. Flight Parameter Interpretation
3. System Health Assessment
4. Priority Alerts
5. Potential Contributing Factors
6. Recommended Verification Steps
7. Assessment Limitations

## Technology Stack

- **Python** — Core application and logic
- **Streamlit** — Interactive dashboard
- **OpenRouter API** — LLM API access
- **Anthropic Claude** — AI-powered flight assessment
- **Requests** — HTTP communication with OpenRouter
- **python-dotenv** — Environment variable management
- **Pandas** — Data handling
- **Plotly** — Telemetry visuals

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Skylar-Jewel/AAM-FlightAssist.git
cd AAM-FlightAssist
```

### 2. Create a Python virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file:

```bash
cp .env.example .env
```

Add your OpenRouter API key and model configuration:

```env
OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_MODEL=anthropic/claude-sonnet-5.5
```

Use your own API key. Please never commit `.env` or expose API credentials in source code!!!

### 5. Run the application

```bash
streamlit run app.py
```

Streamlit will provide a local URL:

```text
http://localhost:8501
```

Open the URL in your browser to interact with the dashboard.

## Testing the AI Engine

The AI assessment can be tested independently of the Streamlit interface:

```bash
python test_openrouter.py
```

The test generates telemetry for the selected scenario, evaluates it using the monitoring engine, and sends the results to Claude for assessment.

To test a different scenario, change 'scenario' . 

## Current Development Status

The current prototype includes:

-  Modular Python application structure.

-  Interactive Streamlit dashboard.

-  Scenario-based telemetry generation.

-  Deterministic monitoring and alert generation.

-  OpenRouter API integration with Claude.

-  Structured, context-aware AI flight assessments.

-  Independent AI assessment testing.

## Potential Future Development

-  Integration of live or external weather data.

-  More realistic aircraft and propulsion-system simulation.

-  Historical telemetry and trend analysis.

-  Additional abnormal-flight and emergency scenarios.

-  Retrieval-augmented generation (RAG) using aviation reference documentation.

-  Google Gemini integration and model comparison.

-  Improved alert prioritization and explainability.

-  Deployment to Google Cloud.

-  Expanded automated testing and validation.
