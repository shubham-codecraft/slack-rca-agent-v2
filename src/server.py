import uvicorn
import logging
from fastapi import FastAPI
from contextlib import asynccontextmanager

from .config import get_settings
from .core.chunk import TreeSitterChunker
from .core.document_processor import DocumentProcessor
from .core.embeddings import VoyageEmbeddingProvider
from .core.indexing_service import IndexingService
from .infrastructure.vectorstore import ChromaVectorStore
from .infrastructure.github import GithubService

from .api.slack_webhook import router as slack_router


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s:%(funcName)s:%(lineno)d - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)


def build_indexing_service() -> IndexingService:
    settings = get_settings()
    embeddings = VoyageEmbeddingProvider(
        api_key=settings.voyage_api_key,
        model=settings.voyage_model,
    )
    logger.info("Using embedding provider: %s", type(embeddings).__name__)
    vector_store = ChromaVectorStore(
        collection_name=settings.chroma_collection_name,
        persist_directory=settings.chroma_persist_directory,
        embeddings=embeddings,
    )
    logger.info("Initialized vector store with collection name '%s' at '%s'.",
                settings.chroma_collection_name, settings.chroma_persist_directory)
    return IndexingService(
        vector_store=vector_store,
        document_processor=DocumentProcessor(
            vector_store=vector_store,
            chunker=TreeSitterChunker(),
        ),
        github_service=GithubService(settings=settings),
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up...")
    build_indexing_service().index_if_empty()
    yield
    logger.info("Shutting down...")


app = FastAPI(title="Slack Jira Automation Agent", version="1.0.0", lifespan=lifespan)

app.include_router(slack_router)

@app.get("/")
def health_check():
    return {"status": "ok"}


def main():
    settings = get_settings()
    uvicorn.run("src.server:app", host="0.0.0.0", port=settings.port, reload=False, log_level="info")


if __name__ == "__main__":
    main()