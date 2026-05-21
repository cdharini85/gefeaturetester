# Gemini Enterprise Feature Tester (Sample ADK Agent)

A production-ready Google Agent Development Kit (ADK) agent designed to answer questions about Google Cloud product features, specifically focusing on **Gemini Enterprise**.

The agent demonstrates advanced ADK capabilities, including custom tool integration (`FunctionTool`) and cross-session memory personalization leveraging Gemini Enterprise saved memories (`PersonalizedAgent`).

---

## ✨ Features

- **Product Feature Querying**: Incorporates a mock tool `get_product_feature` to retrieve specific information on security, scalability, and other enterprise features.
- **Memory Personalization**: Inherits from `PersonalizedAgent`, allowing it to retrieve user profiles from the Gemini Enterprise Memory Bank to tailor responses to the user's department and preferred name.
- **Unified Lifecyle Management**: Built, evaluated, deployed, and published using the official `google-agents-cli` toolchain.

---

## 📁 Project Structure

```text
gefeaturetester/
├── agent.py                    # Core agent definition and tool logic
├── .env                        # GCP configuration (Project ID, Location, Engine ID)
├── pyproject.toml              # Project metadata and dependency configuration
├── deployment_metadata.json    # Deployment tracking metadata
├── README.md                   # Documentation
└── tests/                      # Evaluation and testing suites
```

---

## 🚀 Quick Start (Local Development)

### 1. Prerequisites
- **uv**: Python package manager ([Install Guide](https://docs.astral.sh/uv/getting-started/installation/))
- **agents-cli**: Google Agents CLI (`uv tool install google-agents-cli`)
- **Google Cloud SDK**: Configured with active credentials (`gcloud auth login --update-adc`)

### 2. Environment Configuration & `AGENT_ENGINE_ID` Lifecycle
Ensure your `.env` file contains your Google Cloud Project and Location:
```env
GOOGLE_CLOUD_PROJECT=data-science-464008
GOOGLE_CLOUD_LOCATION=us-central1
AGENT_ENGINE_ID=dummy-engine-id
```

> [!NOTE]
> **Understanding `AGENT_ENGINE_ID`**:
> - **Local Development**: Because `PersonalizedAgent.set_up()` enforces strict startup validation (`if not self.agent_engine_id: raise RuntimeError`), `dummy-engine-id` is provided as a placeholder so you can test your tool logic locally in `agents-cli playground` without errors.
> - **Post-Deployment Auto-Wiring**: When you run `agents-cli deploy`, Vertex AI generates the actual Reasoning Engine ID. The CLI automatically records this real ID into `deployment_metadata.json`.
> - **Publishing**: When you run `agents-cli publish gemini-enterprise`, the CLI automatically reads the true deployed ID from `deployment_metadata.json`—no manual `.env` updates required!


### 3. Install Dependencies
Sync your virtual environment:
```bash
agents-cli install
```

### 4. Run Local Playground
Start the interactive ADK Web Playground server (auto-reloads on code changes):
```bash
agents-cli playground --port 8085
```
Access the web UI at: [http://127.0.0.1:8085/dev-ui/?app=gefeaturetester](http://127.0.0.1:8085/dev-ui/?app=gefeaturetester)

---

## 📦 Deployment & Publishing

For a comprehensive, step-by-step walkthrough of how this agent was set up with OAuth, deployed to Vertex AI Agent Engine, and registered with your Gemini Enterprise catalog, please refer to the:
* **[Comprehensive Implementation & Deployment Guide (Walkthrough)](file:///Users/dharinic/Documents/ASP/test/implementation_guide.md)**

### 1. Cloud Deployment
To trigger a fresh, non-blocking deployment to your Vertex AI runtime with secure identity:
```bash
agents-cli deploy \
  --project data-science-464008 \
  --region us-central1 \
  --agent-identity \
  --no-wait \
  --no-confirm-project \
  --requirements-file gefeaturetester/app_utils/.requirements.txt \
  --update-env-vars GOOGLE_GENAI_USE_VERTEXAI=True
```
Verify the status of your build:
```bash
agents-cli deploy --status --project data-science-464008 --region us-central1
```

### 2. Publish to Gemini Enterprise Catalog
Register the deployed Reasoning Engine ID directly with your Gemini Enterprise App:
```bash
agents-cli publish gemini-enterprise \
  --gemini-enterprise-app-id projects/410895463106/locations/global/collections/default_collection/engines/ge-dharinic_1779170429835 \
  --display-name "Gemini Enterprise Feature Tester" \
  --description "An agent that answers questions about Google Cloud features and Gemini Enterprise."
```

---

## 🛠️ Available CLI Commands

| Command | Purpose |
|---------|---------|
| `agents-cli install` | Sync virtual environment dependencies |
| `agents-cli playground` | Launch interactive local testing server |
| `agents-cli lint` | Check code quality and formatting |
| `agents-cli deploy` | Deploy agent to Vertex AI Agent Runtime |
| `agents-cli publish gemini-enterprise` | Register agent with Gemini Enterprise |
