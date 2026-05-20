import os
import logging
from pathlib import Path

from langchain_core.documents import Document

from ..infrastructure.vectorstore import VectorStore
from .chunk import Chunker

logger = logging.getLogger(__name__)

DEFAULT_EXTENSIONS = frozenset({".py", ".ts", ".js", ".java", ".go", ".md"})


class DocumentProcessor:
    def __init__(
        self,
        vector_store: VectorStore,
        chunker: Chunker,
        supported_extensions: frozenset[str] = DEFAULT_EXTENSIONS,
    ):
        self.vector_store = vector_store
        self.chunker = chunker
        self.supported_extensions = supported_extensions

    def process_documents(
        self,
        file_paths: list[str],
        local_path: str,
    ) -> int:
        """Chunk and index all supported source files.

        Args:
            file_paths: relative file paths to process (usually from git ls-files).
            local_path: root directory the paths are relative to.

        Returns:
            Number of chunks indexed.
        """
        documents: list[Document] = []

        for rel_path in file_paths:
            full_path = Path(local_path) / rel_path
            if not self._is_supported(full_path):
                continue

            try:
                source_code = full_path.read_text(encoding="utf-8", errors="ignore")
            except OSError as exc:
                logger.warning("Could not read %s: %s", full_path, exc)
                continue

            chunks = self.chunker.chunk(source_code)
            for i, chunk in enumerate(chunks):
                if not chunk.strip():  # Skip empty chunks
                    continue
                documents.append(
                    Document(
                        page_content=chunk,
                        metadata={"source": rel_path, "chunk_index": i},
                    )
                )

        if documents:
            self.vector_store.add_documents(documents)
            logger.info("Indexed %d chunks from %d files.", len(documents), len(file_paths))

        return len(documents)

    def _is_supported(self, path: Path) -> bool:
        return path.suffix in self.supported_extensions