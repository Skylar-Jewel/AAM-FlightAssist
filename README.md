
# AAM FlightAssist AI — Advanced Air Mobility Flight Assistant

**An AI-powered flight monitoring and decision-support prototype for Advanced Air Mobility (AAM).**

AAM FlightAssist AI explores how artificial intelligence can support operators of Advanced Air Mobility aircraft by making complex flight-system information easier to interpret. The platform combines simulated aircraft telemetry, deterministic monitoring algorithms, and large language model (LLM) reasoning to identify potential abnormalities and generate context-aware flight assessments.

Designed around emerging AAM and electric vertical takeoff and landing (eVTOL) operations, the project focuses on scenarios involving battery conditions, propulsion degradation, abnormal weather, sensor failures, and other irregular flight conditions.

The goal is to bridge the gap between raw aircraft telemetry and actionable operational understanding through an intuitive interface and AI-assisted decision support.

> **Disclaimer:** AAM FlightAssist AI is an experimental demonstration prototype. It uses simulated telemetry and illustrative monitoring thresholds. It is not certified aviation software, an aircraft control system, or a replacement for pilot training, aircraft documentation, or approved operating procedures. It does not determine whether an aircraft is safe to fly.

---

## Current Features

- **Interactive Flight Dashboard:** Streamlit-based interface for monitoring simulated aircraft telemetry, system conditions, and assessment results.
- **Scenario-Based Simulation:** Generates flight telemetry for baseline conditions and selected abnormal operating scenarios.
- **Deterministic Monitoring Engine:** Evaluates telemetry against configurable demonstration thresholds and generates structured alerts.
- **AI-Powered Flight Assessment:** Uses Anthropic Claude through the OpenRouter API to interpret telemetry, monitoring results, and potential system abnormalities.
- **Context-Aware AI Reasoning:** Supplies the LLM with flight phase, scenario descriptions, aviation units, system status, monitoring alerts, and known data limitations.
- **Retrieval-Augmented Generation (RAG):** Incorporates aviation reference information into the assessment pipeline to provide additional context for AI-generated responses.
- **Telemetry Visualization:** Displays flight parameters, temperature comparisons, system conditions, and monitoring alerts.
- **Cloud Deployment:** Deployed through Google Cloud to make the application accessible through a hosted web interface.

---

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
│   └── Aviation reference documents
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
│   └── Separate API/LLM reference project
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
| `simulation/telemetry_generator.py` | Generates simulated aircraft telemetry and scenarios |
| `monitoring/rules_engine.py` | Evaluates telemetry against configured thresholds |
| `monitoring/situation_assessment.py` | Additional situation assessment functionality |
| `ai/openrouter.py` | Builds assessment context and communicates with Claude through OpenRouter |
| `ai/gemini.py` | Experimental module for potential Google Gemini integration |
| `ai/rag.py` | Retrieves relevant aviation reference information |
| `data/weather.py` | Weather-related data functionality |
| `test_openrouter.py` | Independently tests the AI assessment pipeline |
| `requirements.txt` | Python dependencies |
| `.env.example` | Example environment-variable configuration |

Some modules remain experimental or are reserved for future development.

---

## Simulation Scenarios

The simulation currently supports several operating conditions:

| Scenario | Simulated Condition |
|---|---|
| `normal` | Baseline telemetry without intentional abnormalities |
| `battery_failure` | Elevated battery temperature |
| `weather` | Increased simulated wind speed |
| `motor_failure` | Elevated motor temperature and degraded propulsion status |
| `sensor_failure` | Disconnected sensor status |
| `combined` | Multiple abnormalities involving battery temperature, wind, and propulsion temperature |

These scenarios demonstrate how the monitoring and AI assessment components respond to different conditions. They are illustrative scenarios, not validated aircraft failure models.

---

## Telemetry Parameters and Units

| Parameter | Field | Unit |
|---|---|---|
| Altitude | `altitude_ft` | Feet (ft) |
| Airspeed | `airspeed_kt` | Knots (kt) |
| Vertical Speed | `vertical_speed_fpm` | Feet per minute (ft/min) |
| Wind Speed | `wind_kt` | Knots (kt) |
| Battery Temperature | `battery_temp_c` | Degrees Celsius (°C) |
| Battery Charge | `battery_pct` | Percent (%) |
| Motor Temperature | `motor_temp_c` | Degrees Celsius (°C) |
| Propulsion Status | `motor_status` | Status value |
| Sensor Status | `sensor_status` | Status value |
| Flight Phase | `flight_phase` | Flight phase context |

**Simulation limitations:** Current telemetry is generated for demonstration purposes. Aircraft-specific operating limits, historical trends, wind direction, gust measurements, and other operational parameters may not be represented.

---

## Deterministic Monitoring Engine

The monitoring engine evaluates generated telemetry and returns structured alerts.

Current monitoring conditions include:

- Sensor disconnection.
- Elevated battery temperature.
- Increased wind speed.
- Elevated motor temperature.
- Low battery charge.
- Degraded propulsion status.

Alerts contain structured information such as:

- Severity.
- Affected parameter.
- Observed value.
- Configured threshold.
- Comparison condition.
- Measurement unit.
- Explanatory message.

The monitoring engine provides a consistent, rule-based foundation for identifying potential abnormalities before they are passed to the AI assessment engine.

All thresholds are configurable demonstration values and must not be interpreted as certified aircraft operating limits.

---

## AI Assessment Engine

The AI assessment engine uses the OpenRouter API to communicate with Anthropic Claude.

The `ai/openrouter.py` module:

1. Loads API configuration from environment variables.
2. Builds a structured assessment context from telemetry and monitoring alerts.
3. Separates critical alerts from warnings.
4. Includes scenario information, flight phase, system status, measurement units, and data limitations.
5. Retrieves relevant aviation reference information through the RAG pipeline.
6. Sends the assessment context to Claude through the OpenRouter chat completions API.
7. Returns a structured natural-language assessment to the application.

### AI Assessment Sections

The generated flight assessment is organized into seven sections:

1. **Flight Situation** — Overview of the current simulated flight conditions.
2. **Flight Parameter Interpretation** — Explanation of relevant telemetry values.
3. **System Health Assessment** — Interpretation of battery, propulsion, and sensor conditions.
4. **Priority Alerts** — Identification and prioritization of monitoring alerts.
5. **Potential Contributing Factors** — Possible explanations for observed abnormalities.
6. **Recommended Verification Steps** — Suggested checks for further investigation.
7. **Assessment Limitations** — Uncertainties, missing data, and limitations of the assessment.

The LLM provides interpretation and explanation rather than independently controlling aircraft systems or determining flight safety.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Streamlit | Interactive dashboard and user interface |
| OpenRouter API | LLM API integration |
| Anthropic Claude | AI-powered flight assessment |
| Retrieval-Augmented Generation (RAG) | Aviation reference retrieval |
| Requests | HTTP communication |
| python-dotenv | Environment variable management |
| Pandas | Data handling |
| Plotly | Telemetry visualization |
| Google Cloud | Application hosting and deployment |

---

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/Skylar-Jewel/AAM-FlightAssist.git
cd AAM-FlightAssist
```

### 2. Create a Python Virtual Environment

```bash
python3 -m venv .venv
```

Activate the environment:

**Linux / WSL / macOS**

```bash
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a local `.env` file:

```bash
cp .env.example .env
```

Add your OpenRouter API configuration:

```env
OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_MODEL=your_configured_model
```

Use your own API key and configured model identifier.

**Security reminder:** Never commit `.env` files, expose API credentials in source code, or publish API keys in screenshots or documentation.

### 5. Run the Application

```bash
streamlit run app.py
```

Streamlit will provide a local URL:

```text
http://localhost:8501
```

Open the URL in your browser to interact with the dashboard.

---

## Testing the AI Engine

The AI assessment pipeline can be tested independently of the Streamlit interface:

```bash
python test_openrouter.py
```

The test generates telemetry for the selected scenario, evaluates it using the monitoring engine, and sends the results to Claude for assessment.

To test a different scenario, modify the scenario selection in the test script.

---

## Deployment

AAM FlightAssist is deployed using Google Cloud, allowing the Streamlit application to be accessed through a hosted web interface.

The deployment workflow uses Google Cloud Build and Cloud Run to build and host the application.

Future deployment improvements may include:

- Automated deployment from GitHub.
- Improved application logging and monitoring.
- Secure cloud secret management.
- Resource optimization and cost management.
- More robust application availability and error handling.

---

## Current Development Status

The project has progressed from an initial telemetry simulation into an integrated AI-assisted monitoring prototype.

| Component | Status |
|---|---|
| Modular Python architecture | Implemented |
| Interactive Streamlit dashboard | Implemented |
| Scenario-based telemetry simulation | Implemented |
| Deterministic monitoring engine | Implemented |
| Structured monitoring alerts | Implemented |
| OpenRouter API integration | Implemented |
| Claude flight assessments | Implemented |
| What-if telemetry analysis | Implemented |
| Aviation reference RAG pipeline | Integrated / under development |
| Google Cloud deployment | Deployed |
| Interactive AI chatbot | Planned |
| Geospatial flight visualization | Planned |
| Live weather integration | Planned |
| Historical flight monitoring | Planned |

*Feature status reflects the current development snapshot and should be updated as functionality evolves.*

---

## Future Development Roadmap

AAM FlightAssist is intended to evolve into a more comprehensive AI-assisted flight monitoring and operational awareness platform.

### 1. Geospatial Flight Awareness

Introduce a map-based interface to provide geographic context to simulated flight operations.

Potential capabilities:

- Live or simulated aircraft position tracking.
- Interactive flight paths and route visualization.
- Geographic weather overlays.
- Identification of nearby airports, vertiports, and designated landing areas.
- Geographic context for emergency scenarios.
- Route-based environmental and operational awareness.

### 2. Interactive AI Flight Assistant

Develop a conversational AI interface that allows operators to ask questions about aircraft conditions and system abnormalities.

Potential capabilities:

- Natural-language questions about current telemetry.
- Explanations of active monitoring alerts.
- Follow-up questions about potential contributing factors.
- Retrieval of relevant aviation documentation.
- Context-aware responses based on the selected flight session.
- Conversational exploration of hypothetical scenarios.

The chatbot would act as an additional interface to the monitoring and assessment systems rather than replacing deterministic safety checks.

### 3. Advanced What-If and Scenario Analysis

Expand hypothetical scenario testing into a more comprehensive simulation and analysis environment.

Potential capabilities:

- Multiple simultaneous parameter modifications.
- Comparison of several hypothetical scenarios.
- Battery degradation and propulsion performance simulations.
- Weather-related scenario modeling.
- Emergency and abnormal-flight scenario exploration.
- Visual comparison of baseline and modified telemetry.

### 4. Live Weather and Environmental Data

Integrate external data sources to provide more realistic environmental context.

Potential capabilities:

- Live weather observations and forecasts.
- Wind speed, direction, and gust information.
- Severe weather awareness.
- Geographic weather visualization.
- Weather-based route context.

### 5. Expanded Aviation Knowledge and RAG

Improve the reference retrieval system to support more comprehensive aviation-context reasoning.

Potential capabilities:

- Expanded aviation reference documentation.
- Document-specific retrieval and citations.
- Aircraft-system reference libraries.
- Contextual retrieval based on detected abnormalities.
- Improved source attribution and assessment traceability.

### 6. Advanced AI and Multi-Model Integration

Explore additional AI capabilities and model architectures.

Potential capabilities:

- Google Gemini integration.
- Comparison of different LLM assessment outputs.
- Improved structured AI responses.
- Specialized models for individual assessment tasks.
- More transparent AI reasoning and evidence attribution.

### 7. Operational Awareness and Decision Support

Expand the platform toward a unified operational awareness interface.

Potential capabilities:

- Configurable monitoring profiles.
- More advanced alert prioritization.
- Emergency scenario dashboards.
- Operator notification systems.
- Improved system health visualization.
- Integration with additional simulated aircraft systems.

---

## Project Vision

The long-term vision for AAM FlightAssist AI is to explore how AI, simulation, aviation data, and geospatial awareness can work together to improve the interpretation of complex flight-system conditions.

By combining deterministic monitoring, contextual AI assessments, interactive scenario analysis, and potentially geospatial intelligence, the project aims to demonstrate a more accessible approach to understanding abnormal flight conditions in emerging Advanced Air Mobility operations.

**From telemetry monitoring to intelligent operational awareness.**

---

