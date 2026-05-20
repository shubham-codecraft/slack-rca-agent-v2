import logging
import time
from abc import ABC, abstractmethod
from langchain_chroma import Chroma
from langchain_core.documents import Document

from ..core.embeddings import EmbeddingProvider

logger = logging.getLogger(__name__)

class ReadableVectorStore(ABC):

    @abstractmethod
    def as_retriever(self):
        """Return a LangChain-compatible retriever for similarity search."""
        pass


class WritableVectorStore(ABC):

    @abstractmethod
    def is_empty(self) -> bool:
        """Return True if the store contains no documents."""
        pass

    @abstractmethod
    def add_documents(self, documents: list[Document]) -> None:
        """Persist a list of LangChain Document objects."""
        pass


class VectorStore(ReadableVectorStore, WritableVectorStore):
    """Combined interface for stores that support both reads and writes."""
    pass


class ChromaVectorStore(VectorStore):
    """Chroma-backed vector store."""

    def __init__(
        self,
        collection_name: str,
        persist_directory: str,
        embeddings: EmbeddingProvider,
    ):
        self.collection_name = collection_name
        self.persist_directory = persist_directory
        self._embeddings = embeddings
        self._store = Chroma(
            collection_name=self.collection_name,
            persist_directory=self.persist_directory,
            embedding_function=self._embeddings.get_embedding_function(),
        )

    def is_empty(self) -> bool:
        return (
            len(self._store.get(include=["metadatas"])["metadatas"]) == 0
        )

    def add_documents(self, documents):
        batch_size = 10
        total_batches = (len(documents) + batch_size - 1) // batch_size
        for i in range(0, len(documents), batch_size):
            batch = documents[i:i + batch_size]
            batch_num = i // batch_size + 1
            logger.info("Indexing batch %d/%d (%d docs)", batch_num, total_batches, len(batch))
            self._store.add_documents(batch)
            if i + batch_size < len(documents):
                logger.info("Waiting 20s to respect Voyage rate limit...")
                time.sleep(20)
        logger.info("Indexed %d documents total.", len(documents))

    def as_retriever(self):
        return self._store.as_retriever()