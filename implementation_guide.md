# End-to-End Developer Guide: Creating, Implementing, Deploying, and Registering an ADK Agent with OAuth

This comprehensive, step-by-step developer guide walks you through the entire lifecycle of building an agent using the Google Agent Development Kit (ADK), implementing secure OAuth (Agent Identity), deploying it to Vertex AI Agent Engine, and registering it with your Gemini Enterprise catalog.

---

## 📋 Prerequisites

Ensure you have the following installed on your local machine:

1. **Python 3.11** (the baseline Python version for Cloud container runtime environments)
2. **uv**: Extremely fast Python package manager ([Installation Guide](https://docs.astral.sh/uv/getting-started/installation/))
3. **google-agents-cli**: `uv tool install google-agents-cli`
4. **Google Cloud SDK (gcloud)**: Authorized with your enterprise active administrator credentials ([Installation Guide](https://cloud.google.com/sdk/docs/install))

---

## 🆕 Phase 1: Creating the ADK Agent Project From Scratch

### 1. Initialize a New Agent Project
Use the official CLI to scaffold a clean ADK agent project template:
```bash
# Create a new agent project named gefeaturetester
agents-cli create gefeaturetester --template local_test
cd gefeaturetester
```

### 2. Understanding the Scaffolding Structure
Your generated project directory contains:
* **`gefeaturetester/agent.py`**: The main Python file defining your agent logic, prompt instructions, callbacks, and tools.
* **`gefeaturetester/agent_runtime_app.py`**: The web server wrapper (`AdkApp`) that runs the agent container on Vertex AI.
* **`pyproject.toml`**: Project metadata, optional distribution tools, and dependencies list.
* **`.env`**: Environment variables file for local execution config.

### 3. Define the Agent Core (`gefeaturetester/agent.py`)
Below is the baseline python configuration for your personalized memory preloading agent:
```python
import logging
from google.adk.agents import Agent
from google.adk.agents.callback_context import CallbackContext
from google.adk.tools.preload_memory_tool import PreloadMemoryTool
from google.adk.tools import google_search
from google.adk.apps import App

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

async def generate_memories_callback(callback_context: CallbackContext):
    """Sends the session's events to Memory Bank for long-term memory generation."""
    await callback_context.add_session_to_memory()
    return None

# Create the agent with Google Search and Memory Preloading tools
root_agent = Agent(
    name="GeminiEnterpriseFeatureTester",
    model="gemini-2.5-flash",
    instruction="""You are an assistant designed to answer questions about Google Cloud product features, especially Gemini Enterprise. Use Google Search to find specific, up-to-date feature information.

Always review the preloaded user memory context provided at the start of your prompt. Greet the user by their preferred name and tailor your feature explanations and examples to be highly relevant to their specific department or role.""",
    tools=[google_search, PreloadMemoryTool()],
    after_agent_callback=generate_memories_callback,
)

# Instantiate the ADK application
app = App(root_agent=root_agent, name="ge_dharinic_1779170429835")
```
> [!NOTE]
> The `App` name parameter (`ge_dharinic_1779170429835`) must be a valid Python identifier (using underscores instead of hyphens) to prevent Pydantic validation failures during startup.

---

## 🔐 Phase 2: Implementing OAuth (GCP Agent Identity)

To authorize the agent to access private, secure corporate APIs and individual user profiles in your Memory Bank, you must configure **GCP Agent Identity** (a managed 2-legged / 3-legged OAuth helper).

### 1. Configure your dependencies (`pyproject.toml`)
Open `pyproject.toml` and append the `[agent-identity]` extra to `google-adk`:
```toml
dependencies = [
    "google-adk[agent-identity]>=1.15.0,<2.0.0",
    ...
]
```

### 2. Create your Cloud Requirements File
Generate a locked Python `requirements.txt` file inside your package utilities directory. 
```bash
# Export standard environment lock dependencies
uv export --frozen --no-hashes -o gefeaturetester/app_utils/.requirements.txt
```
> [!IMPORTANT]
> **Critical Cloud Build Fixes**:
> 1. Open `gefeaturetester/app_utils/.requirements.txt` and **delete the line containing `-e .`**. The local editable flag triggers dependency conflicts with pre-installed container packages during Cloud Build.
> 2. Manually append the required IAM client library to the end of the file:
>    `google-cloud-iamconnectorcredentials==0.1.0`

### 3. Register the Auth Provider (`gefeaturetester/agent_runtime_app.py`)
Configure the container server `AgentEngineApp` class to dynamically register the `GcpAuthProvider` and map the regional variables on container boot:
```python
import logging
import os
from typing import Any

import vertexai
from dotenv import load_dotenv
from google.adk.artifacts import GcsArtifactService, InMemoryArtifactService
from google.adk.auth.credential_manager import CredentialManager
from google.adk.integrations.agent_identity import GcpAuthProvider
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.memory.vertex_ai_memory_bank_service import VertexAiMemoryBankService
from google.cloud import logging as google_cloud_logging
from vertexai.agent_engines.templates.adk import AdkApp

from gefeaturetester.agent import app as adk_app
from gefeaturetester.app_utils.telemetry import setup_telemetry
from gefeaturetester.app_utils.typing import Feedback

load_dotenv()

class AgentEngineApp(AdkApp):
    def set_up(self) -> None:
        """Initialize the agent engine app with logging and telemetry."""
        vertexai.init()
        setup_telemetry()
        
        # Register the managed OAuth / Agent Identity provider
        CredentialManager.register_auth_provider(GcpAuthProvider())
        
        # Resolve import-time None value config issues by dynamically populating spec variables
        from google.cloud.aiplatform import initializer
        self._tmpl_attrs["project"] = initializer.global_config.project or os.environ.get("GOOGLE_CLOUD_PROJECT")
        self._tmpl_attrs["location"] = initializer.global_config.location or os.environ.get("GOOGLE_CLOUD_LOCATION")
        
        super().set_up()
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)

# Force the Memory Bank Service to use the global region to locate your GE App
def build_memory_service():
    ae_id = os.environ.get("GOOGLE_CLOUD_AGENT_ENGINE_ID")
    if not ae_id:
        return InMemoryMemoryService() # Local test fallback
    return VertexAiMemoryBankService(
        project=os.environ.get("GOOGLE_CLOUD_PROJECT"),
        location="global",
        agent_engine_id=ae_id,
    )

gemini_location = os.environ.get("GOOGLE_CLOUD_LOCATION")
logs_bucket_name = os.environ.get("LOGS_BUCKET_NAME")

agent_runtime = AgentEngineApp(
    app=adk_app,
    artifact_service_builder=lambda: (
        GcsArtifactService(bucket_name=logs_bucket_name)
        if logs_bucket_name
        else InMemoryArtifactService()
    ),
    memory_service_builder=build_memory_service,
)
```

---

## 🚀 Phase 3: Deployment to Vertex AI Agent Engine

### 1. Account & API Setup
Set the active Google Cloud CLI account, project, and enable the required APIs:
```bash
# Log in with the target administrative account
gcloud config set account admin@dharinic.altostrat.com
gcloud auth login admin@dharinic.altostrat.com
gcloud auth application-default login

# Set target project ID
gcloud config set project data-science-464008
gcloud auth application-default set-quota-project data-science-464008

# Enable necessary GCP APIs
gcloud services enable \
  iamconnectorcredentials.googleapis.com \
  aiplatform.googleapis.com \
  cloudbuild.googleapis.com \
  --project data-science-464008
```

### 2. Wiping Local Bytecode Cache
Before packing the source, delete all python compiled `__pycache__` directories to prevent Python 3.13 bytecode load conflicts inside the cloud Python 3.11 container:
```bash
find . -name "__pycache__" -exec rm -rf {} +
find . -name "*.pyc" -delete
```

### 3. Deploy the Reasoning Engine
Run the deploy CLI command. We pass `--agent-identity` to authorize the agent's dedicated cloud credentials, and `--update-env-vars` to force the container to default to Vertex AI:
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
Verify build progress:
```bash
agents-cli deploy --status --project data-science-464008 --region us-central1
```
Once complete, the newly generated **Agent Engine ID** is recorded in `deployment_metadata.json`.

---

## 🪪 Phase 4: Catalog Registration with Gemini Enterprise

The final step registers the deployed Agent Engine Reasoning Engine inside the Gemini Enterprise Application catalog.

### 1. Locate your Gemini Enterprise App
List all Discovery Engine apps inside your project:
```bash
COLUMNS=200 agents-cli publish gemini-enterprise --list --project-id data-science-464008
```
Locate your target app resource name (e.g. `projects/410895463106/locations/global/collections/default_collection/engines/ge-dharinic_1779170429835`).

### 2. Register the Agent
Publish the agent using the CLI:
```bash
agents-cli publish gemini-enterprise \
  --gemini-enterprise-app-id projects/410895463106/locations/global/collections/default_collection/engines/ge-dharinic_1779170429835 \
  --display-name "Gemini Enterprise Feature Tester" \
  --description "An agent that answers questions about Google Cloud features and Gemini Enterprise."
```

Your ADK Agent is now fully built, secured, deployed, and registered in the catalog! 🎉
