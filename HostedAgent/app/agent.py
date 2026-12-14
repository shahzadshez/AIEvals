from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver

from .prompt import SYSTEM_PROMPT
from .config import Settings
from .schemas import Answer
from .tools import REFUND_TOOLS


def build_agent():
    settings = Settings.from_env()
    model = init_chat_model(
        model=settings.gemini_model,
        model_provider="google_genai",
        api_key=settings.gemini_api_key,
        timeout=settings.gemini_timeout_seconds,
        max_retries=settings.gemini_max_retries,
    )
    return create_agent(
        model=model,
        tools=REFUND_TOOLS,
        system_prompt=SYSTEM_PROMPT,
        response_format=Answer,
        checkpointer=InMemorySaver(),
    )
