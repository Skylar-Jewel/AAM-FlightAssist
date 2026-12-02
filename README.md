# AAM FlightAssist AI

**AI-Assisted Flight Monitoring and Decision Support for Advanced Air Mobility (AAM)**

AAM FlightAssist AI is a demonstration application that combines simulated aircraft telemetry, deterministic monitoring rules, and an LLM-powered assessment workflow. It is designed to help users interpret simulated abnormal conditions, understand monitoring alerts, and identify information or system checks that may warrant further investigation.

> **Safety notice:** This project is a hackathon demonstration. Aircraft measurements and monitoring thresholds are simulated and illustrative; they are not certified aircraft operating limits. The application is not an aircraft control system, flight authority, or replacement for pilots, approved aircraft procedures, or emergency checklists. It must not be used to authorize takeoff, landing, or continued flight.

## Features

- **Interactive Streamlit dashboard** for viewing simulated aircraft telemetry and monitoring status.
- **Manual and automatic telemetry modes** for exploring individual scenarios or observing telemetry updates over time.
- **Scenario-based simulation** for demonstrating normal and abnormal aircraft/system conditions.
- **Deterministic monitoring engine** that evaluates telemetry against predefined demonstration rules and generates alerts.
- **On-demand AI flight assessment** that interprets the currently displayed telemetry and monitoring alerts when the user requests a report.
- **Assessment history** that retains the latest reports during the current Streamlit session.
- **Retrieval-augmented generation (RAG) support** for using project reference documents when the document-retrieval component is configured.

The deterministic monitoring engine is responsible for rule-based alert generation. The AI component provides an additional interpretation of the available information; it does not replace or override the monitoring rules.

## System architecture

The application is organized into the following main components:

| Component | Responsibility |
|---|---|
| `app.py` | Streamlit application, dashboard, simulation controls, alert display, AI assessment interface, and session report history |
| `simulation/` | Simulated telemetry generation, scenario configuration, and simulation state updates |
| `monitoring/` | Deterministic evaluation of telemetry and generation of monitoring alerts |
| `ai/openrouter.py` | OpenRouter API integration used to generate AI flight assessments |
| `ai/rag.py` | Document retrieval and supporting RAG functionality |
| `documents/` | Reference PDF documents used by the retrieval component |
| `vectorstore/` | Generated or precomputed document chunks and embedding data, when included in the repository |
| `data/` | Supporting application data, if included in the checkout |
| `requirements.txt` | Python dependencies |
| `.env.example` | Template for required and optional environment variables |

Some optional folders or generated vector-store files may not be present in every checkout. The application can only retrieve from documents and vector data that are available and configured in the local environment.

## Requirements

- Git
- Python 3.12 (the development environment used for this project)
- An OpenRouter API key for AI-generated flight assessments
- Internet access when calling the OpenRouter API
- A Google Gemini API key only if the configured document-embedding/RAG workflow requires Gemini to create or refresh embeddings

The telemetry simulator and deterministic monitoring logic are local application components. AI assessment generation requires access to the configured external model provider.

## Local setup

### 1. Clone the public repository

```bash
git clone https://github.com/<YOUR-USERNAME>/<YOUR-REPOSITORY>.git
cd AAM-FlightAssist
```

Replace the repository URL with the public GitHub URL for the submitted project.

### 2. Create and activate a virtual environment

**Linux / macOS / WSL**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

Upgrade pip and install the pinned project dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file from the example template:

**Linux / macOS / WSL**

```bash
cp .env.example .env
```

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

Open `.env` and enter your own API key values:

```dotenv
# Required for AI-generated flight assessments
OPENROUTER_API_KEY=your_openrouter_api_key

# Optional: model identifier; defaults to the model configured by the application
OPENROUTER_MODEL=anthropic/claude-sonnet-5.5

# Optional: only needed when the configured RAG/embedding workflow uses Gemini
GOOGLE_API_KEY=your_google_gemini_api_key

# Configurable token limits
MAX_OUTPUT_TOKENS = 
```

**API key notes**

- Create an OpenRouter key through your OpenRouter account and place it in `OPENROUTER_API_KEY`.
- `OPENROUTER_MODEL` is optional; if omitted, the application uses its configured default model.
- A Gemini key is not needed for ordinary telemetry simulation or deterministic alert evaluation. It is only needed for RAG operations that generate embeddings through Gemini.
- Keep `.env` local. Never commit API keys, service-account files, or other credentials to GitHub.

### 5. Check the Python files

From the repository root, run:

```bash
python -m py_compile app.py ai/openrouter.py ai/rag.py
```

A successful command produces no output. If a module listed above is not present in your checkout, remove that path from the command and check the files that do exist.

### 6. Start the application

```bash
streamlit run app.py
```

Streamlit will print a local URL, usually:

```text
http://localhost:8501
```

Open that address in a browser. Keep the terminal and virtual environment active while using the application.

## Using the application

1. Open the dashboard and review the current simulated telemetry.
2. Choose **Manual** telemetry mode to select and apply a specific scenario, or **Automatic** mode to observe the simulation update.
3. Review the telemetry values and any deterministic monitoring alerts.
4. Select **Generate AI Assessment** to request an AI interpretation of the telemetry currently displayed.
5. Review the generated assessment and, when available, previous reports in the assessment-history section.

AI assessments are generated on demand and require a working OpenRouter configuration. The latest report history is held in the active Streamlit session and is not a persistent database.

## Reference documents and RAG

Reference PDFs belong in `documents/` (including any relevant subfolders). The RAG component uses the configured document and vector-store workflow to retrieve relevant passages for an assessment.

If the repository includes precomputed files in `vectorstore/`, retain the expected directory structure when cloning or deploying. If the vector store is not included, follow the indexing or embedding-generation procedure provided by the current source code before expecting document retrieval to work. The exact indexing command depends on the scripts included in the submitted repository; do not assume that simply adding a PDF automatically builds the vector store.

If RAG is not configured, the dashboard's simulation and deterministic monitoring features can still be explored, but document retrieval will not be available.

## Testing and troubleshooting

### Check Python syntax

```bash
python -m py_compile app.py ai/openrouter.py ai/rag.py
```

### Test the OpenRouter integration

If `test_openrouter.py` is included, run:

```bash
python test_openrouter.py
```

This test contacts the configured API provider. It therefore requires a valid `OPENROUTER_API_KEY`, internet access, and an available model/provider account. API usage may incur charges depending on the provider and account.

## Deployment notes (Google Cloud Run)

The application can be deployed as a containerized Streamlit service on Google Cloud Run. The deployed service must receive its API credentials through secure configuration; do not copy a local `.env` file into the image or commit it to the repository.

At a high level:

1. Create or select a Google Cloud project and enable the Cloud Run and Artifact Registry/build services required by your deployment method.
2. Store `OPENROUTER_API_KEY` in Google Secret Manager.
3. Grant the Cloud Run service identity permission to access that secret.
4. Configure the Cloud Run service to expose the Streamlit application on the port supplied by the `PORT` environment variable (the container command/configuration must start Streamlit listening on `0.0.0.0`).
5. Map the secret to the `OPENROUTER_API_KEY` environment variable and set non-secret configuration such as `OPENROUTER_MODEL` as a normal environment variable.
6. If the deployed RAG workflow needs Gemini, store its API key in Secret Manager as well and map it to the exact variable name expected by the application.
7. Deploy the application and review Cloud Run logs if startup or API requests fail.

Example secret mapping (adapt the secret name and version to your Google Cloud project):

```bash
gcloud run deploy aam-flightassist \
  --source . \
  --region YOUR_REGION \
  --set-secrets OPENROUTER_API_KEY=OPENROUTER_API_KEY:latest \
  --set-env-vars OPENROUTER_MODEL=anthropic/claude-sonnet-5.5
```

This is an illustrative deployment command. It assumes the repository's Cloud Run build configuration starts Streamlit correctly and that the deploying identity and runtime service identity have the required permissions. Add a separate `--set-secrets` mapping for the Gemini key only if the deployed RAG workflow requires it. Never put secret values directly in deployment commands, source files, or public logs.

## Security and safety considerations

- Never commit `.env`, API keys, access tokens, private keys, or cloud service-account credentials!!!
- Use Google Secret Manager or an equivalent secret manager for deployed credentials.
- Restrict cloud IAM permissions to the minimum required by the application.
- Treat generated AI output as advisory text that may be incomplete or incorrect.
- The simulated thresholds are software demonstration values and are not approved aircraft specifications.
