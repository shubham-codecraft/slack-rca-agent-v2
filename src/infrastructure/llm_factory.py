from ..config import Settings
from ..core.llm_provider import (
    LLMProvider,
    GroqLLMProvider
)


def build_llm_provider(settings: Settings) -> LLMProvider:
    provider = settings.llm_provider.lower()
    if provider == "groq":
        return GroqLLMProvider(api_key=settings.groq_api_key, model=settings.groq_model)
    raise ValueError(f"Unsupported LLM provider: {provider}")