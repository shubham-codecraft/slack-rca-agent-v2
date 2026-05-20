from abc import ABC, abstractmethod
from langchain_ollama import OllamaEmbeddings as LangchainOllamaEmbeddings
from langchain_voyageai import VoyageAIEmbeddings


class EmbeddingProvider(ABC):
    """Abstract base for all embedding providers.
    
    Consumers (e.g. VectorStore) depend on this abstraction — not on
    any concrete provider — satisfying the Dependency Inversion Principle.
    """

    @abstractmethod
    def get_embedding_function(self):
        """Return the LangChain-compatible embedding function."""
        pass


class OllamaEmbeddingProvider(EmbeddingProvider):
    """Concrete Ollama embedding provider."""

    def __init__(self, model: str):
        self.model = model

    def get_embedding_function(self):
        return LangchainOllamaEmbeddings(model=self.model)

class VoyageEmbeddingProvider(EmbeddingProvider):
    def __init__(self, api_key: str, model: str = "voyage-code-2"):
        self.api_key = api_key
        self.model = model

    def get_embedding_function(self):
        return VoyageAIEmbeddings(voyage_api_key=self.api_key, model=self.model)