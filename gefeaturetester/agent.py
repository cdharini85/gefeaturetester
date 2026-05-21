import logging
from google.adk.agents import Agent
from google.adk.agents.callback_context import CallbackContext
from google.adk.tools.preload_memory_tool import PreloadMemoryTool
from google.adk.tools import google_search
from google.adk.apps import App

# Configure production-grade logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

async def generate_memories_callback(callback_context: CallbackContext):
    """Sends the session's events to Memory Bank for long-term memory generation."""
    await callback_context.add_session_to_memory()
    return None

# --- Root Agent (Memory Coordinator) ---
# Note: The PreloadMemoryTool and add_session_to_memory callback automatically
# utilize the AGENT_ENGINE_ID environment variable configured in .env.

root_agent = Agent(
    name="GeminiEnterpriseFeatureTester",
    model="gemini-2.5-flash",
    instruction="""You are an assistant designed to answer questions about Google Cloud product features, especially Gemini Enterprise. Use Google Search to find specific, up-to-date feature information.

Always review the preloaded user memory context provided at the start of your prompt. Greet the user by their preferred name and tailor your feature explanations and examples to be highly relevant to their specific department or role.

Be concise and helpful. If you don't have a tool to answer, say so.""",
    tools=[google_search, PreloadMemoryTool()],
    after_agent_callback=generate_memories_callback,
)

app = App(root_agent=root_agent, name="ge_dharinic_1779170429835")
