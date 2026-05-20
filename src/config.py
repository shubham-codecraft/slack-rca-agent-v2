from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Server
    port: int = 8000

    # Slack
    slack_bot_token: str = ""
    slack_signing_secret: str = ""

    # Jira
    jira_base_url: str = ""
    jira_user: str = ""
    jira_email: str = ""
    jira_api_token: str = ""
    jira_project_key: str = "KAN"
    jira_issue_type: str = "Task"

    # GitHub
    github_repo: str = ""
    git_clone_token: str = ""
    backend_branch: str = "main"
    github_repo_path: str = "./repo"
    
    # LLM Provider
    llm_provider: str = "groq"  # Options: openai, groq, anthropic, ollama
    
    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4-turbo-preview"

    # Groq API key
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    # Embeddings
    ollama_model: str = "nomic-embed-text"

    # voyage
    voyage_api_key: str = ""
    voyage_model: str = "voyage-code-2"

    # VectorStore
    chroma_collection_name: str = "codebase"
    chroma_persist_directory: str = "./chroma_db"

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def effective_jira_user(self) -> str:
        # FIX: jira_email is the alias; prefer jira_user if set, fall back to jira_email
        return self.jira_user or self.jira_email

    @property
    def effective_github_repo(self) -> str:
        # FIX: removed reference to non-existent backend_repo_url field
        return self.github_repo


@lru_cache
def get_settings() -> Settings:
    return Settings()