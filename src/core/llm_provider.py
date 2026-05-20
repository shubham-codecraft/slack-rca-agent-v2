from abc import ABC, abstractmethod
from langchain_core.language_models import BaseChatModel
from langchain_groq import ChatGroq

class LLMProvider(ABC):
    """Abstract base for all LLM providers.
    
    Follows the same pattern as EmbeddingProvider —
    consumers depend on this abstraction, not on any concrete SDK.
    """

    @abstractmethod
    def get_llm(self) -> BaseChatModel:
        pass


class GroqLLMProvider(LLMProvider):
    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model

    def get_llm(self) -> BaseChatModel:
        return ChatGroq(api_key=self.api_key, model=self.model)