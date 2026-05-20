import logging
from ..core.document_processor import DocumentProcessor
from ..infrastructure.vectorstore import WritableVectorStore
from ..infrastructure.github import GithubService

logger = logging.getLogger(__name__)


class IndexingService:
    """Checks if the vector store is empty and indexes the repo if so."""

    def __init__(
        self,
        vector_store: WritableVectorStore,
        document_processor: DocumentProcessor,
        github_service: GithubService,
    ):
        self.vector_store = vector_store
        self.document_processor = document_processor
        self.github_service = github_service

    def index_if_empty(self) -> int:
        """Index the repo only when the vector store has no documents.

        Returns:
            Number of chunks indexed, or 0 if the store was already populated.
        """
        if not self.vector_store.is_empty():
            logger.info("Vector store already populated — skipping indexing.")
            return 0

        logger.info("Vector store is empty — cloning and indexing repo.")
        local_path = self.github_service.clone()
        file_paths = self.github_service.list_files()
        return self.document_processor.process_documents(
            file_paths=file_paths,
            local_path=str(local_path),
        )