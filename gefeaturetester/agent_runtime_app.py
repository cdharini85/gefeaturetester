# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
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

# Load environment variables from .env file at runtime
load_dotenv()


class AgentEngineApp(AdkApp):
    def set_up(self) -> None:
        """Initialize the agent engine app with logging and telemetry."""
        vertexai.init()
        setup_telemetry()
        CredentialManager.register_auth_provider(GcpAuthProvider())
        from google.cloud.aiplatform import initializer
        self._tmpl_attrs["project"] = initializer.global_config.project or os.environ.get("GOOGLE_CLOUD_PROJECT")
        self._tmpl_attrs["location"] = initializer.global_config.location or os.environ.get("GOOGLE_CLOUD_LOCATION")
        super().set_up()
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        if gemini_location:
            os.environ["GOOGLE_CLOUD_LOCATION"] = gemini_location

    def register_feedback(self, feedback: dict[str, Any]) -> None:
        """Collect and log feedback."""
        import json
        feedback_obj = Feedback.model_validate(feedback)
        self.logger.info(json.dumps(feedback_obj.model_dump()))

    def register_operations(self) -> dict[str, list[str]]:
        """Registers the operations of the Agent."""
        operations = super().register_operations()
        operations[""] = [*operations.get("", []), "register_feedback"]
        return operations


gemini_location = os.environ.get("GOOGLE_CLOUD_LOCATION")
logs_bucket_name = os.environ.get("LOGS_BUCKET_NAME")


def build_memory_service():
    ae_id = os.environ.get("GOOGLE_CLOUD_AGENT_ENGINE_ID")
    if not ae_id:
        return InMemoryMemoryService()
    return VertexAiMemoryBankService(
        project=os.environ.get("GOOGLE_CLOUD_PROJECT"),
        location="global",  # Forced global to match Discovery Engine region for GE App
        agent_engine_id=ae_id,
    )


agent_runtime = AgentEngineApp(
    app=adk_app,
    artifact_service_builder=lambda: (
        GcsArtifactService(bucket_name=logs_bucket_name)
        if logs_bucket_name
        else InMemoryArtifactService()
    ),
    memory_service_builder=build_memory_service,
)
