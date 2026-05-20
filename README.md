# Slack RCA Agent

An intelligent root cause analysis agent that listens for Slack mentions, searches your codebase using RAG, performs LLM-powered RCA, and automatically creates a Jira ticket — all with live Slack updates at every step.

---

## How it works

1. Someone mentions the bot in Slack with an issue description
2. The agent clones your GitHub repo and indexes it into ChromaDB on startup
3. LangGraph orchestrates the analysis pipeline:
   - Retrieves relevant code chunks via vector search (Voyage AI embeddings)
   - LLM checks if there's enough context — asks user for more if not
   - Generates ticket summary, description, and RCA **in parallel**
   - Creates a Jira ticket with the description and posts RCA as a comment
4. Every step posts a live update in the Slack thread

```
@bot users are unable to submit job applications on Cutshort

🔍 Searching codebase...
✅ Codebase search complete.
🧠 Analysing root cause...
✅ Root cause analysis complete.
🎫 Creating Jira ticket...
✅ Done! Ticket RCA-42 created and assigned to admin: https://your-jira/browse/RCA-42
```

---

## Architecture

```
Slack mention
     │
     ▼
FastAPI webhook  (signature verification)
     │
     ▼
LangGraph agent
     ├── rag_query_node          → ChromaDB vector search
     ├── context_check_node      → LLM judges if context is sufficient
     │        │
     │    needs more? ──► ask user in Slack thread ──► user replies ──► re-runs RAG
     │        │
     │    sufficient?
     │        ▼
     ├── generate_summary_node     ─┐
     ├── generate_description_node  ├─ run in parallel
     ├── generate_rca_node         ─┘
     ├── merge_analysis_node
     └── jira_create_node         → create ticket + post RCA as comment
```

---

## Stack

| Layer | Technology |
|---|---|
| API | FastAPI + Uvicorn |
| Agent | LangGraph |
| LLM | Groq / OpenAI / Anthropic / Ollama (configurable) |
| Embeddings | Voyage AI (`voyage-code-3`) |
| Vector store | ChromaDB |
| Code chunking | tree-sitter |
| Repo indexing | GitHub API + git clone |
| Ticket management | Jira REST API v3 |
| Slack | Raw webhook (no Bolt) |

---

## Folder structure

```
src/
├── config.py                      # Pydantic settings
├── server.py                      # FastAPI app + lifespan startup
│
├── api/
│   └── slack_webhook.py           # Slack event webhook + clarification loop
│
├── core/
│   ├── chunk.py                   # tree-sitter AST chunker
│   ├── embeddings.py              # EmbeddingProvider ABC + VoyageEmbeddingProvider
│   ├── llm_provider.py            # LLMProvider ABC + concrete providers
│   ├── document_processor.py      # File reading + chunk indexing
│   ├── indexing_service.py        # Startup: check vector store, clone + index repo
│   └── agent/
│       ├── state.py               # AgentState TypedDict
│       ├── nodes.py               # All LangGraph node functions
│       └── graph.py               # Graph definition + parallel fan-out
│
└── infrastructure/
    ├── vectorstore.py             # VectorStore ABC + ChromaVectorStore
    ├── github.py                  # Clone, pull, list files
    ├── slack_client.py            # Signature verification + post_message
    └── jira_client.py             # create_ticket + add_rca_comment
```

---

## Setup

### Prerequisites

- Python 3.11–3.13
- [Poetry](https://python-poetry.org/)
- A GitHub repo to index
- Slack app with **Event Subscriptions** enabled (subscribe to `app_mention` and `message.channels`)
- Jira Cloud account
- Voyage AI API key (free at [voyageai.com](https://www.voyageai.com))
- Groq API key (free at [console.groq.com](https://console.groq.com)) — or any supported LLM provider

### Install

```bash
git clone https://github.com/your-org/slack-rca-agent.git
cd slack-rca-agent
poetry install
```

### Environment variables

Create a `.env` file:

```env
# Server
PORT=8000

# Slack
SLACK_BOT_TOKEN=xoxb-...
SLACK_SIGNING_SECRET=...

# GitHub
GITHUB_REPO=owner/repo
GIT_CLONE_TOKEN=ghp_...
BACKEND_BRANCH=main
GITHUB_REPO_PATH=./repo

# LLM (openai | groq | anthropic | ollama)
LLM_PROVIDER=groq
LLM_MODEL=llama-3.1-70b-versatile
GROQ_API_KEY=...

# Voyage AI embeddings
VOYAGE_API_KEY=...
VOYAGE_MODEL=voyage-code-3

# ChromaDB
CHROMA_COLLECTION_NAME=codebase
CHROMA_PERSIST_DIRECTORY=./chroma_db

# Jira
JIRA_BASE_URL=https://your-org.atlassian.net
JIRA_USER=admin@your-org.com
JIRA_API_TOKEN=...
JIRA_PROJECT_KEY=RCA
JIRA_ISSUE_TYPE=Task
```

### Run

```bash
poetry run uvicorn src.server:app --reload
```

On startup the agent will:
1. Clone the configured GitHub repo
2. Chunk and index all supported files (`.py`, `.ts`, `.js`, `.java`, `.go`, `.md`) into ChromaDB
3. Start listening for Slack events at `POST /slack/events`

### Expose locally for Slack

Use [ngrok](https://ngrok.com) to expose your local server:

```bash
ngrok http 8000
```

Set the ngrok URL as your Slack app's **Request URL**:
```
https://your-ngrok-id.ngrok.io/slack/events
```

---
Docker
Run with Docker Compose
```bash

docker compose up --build
```

On first run this builds the image, installs dependencies, and starts the server. ChromaDB data persists in a named volume across restarts.
Run manually

```bash

docker build -t slack-rca-agent .

docker run -p 8000:8000 --env-file .env slack-rca-agent
```
## Switching LLM provider

Only `.env` needs to change — no code modifications:

```env
# Use Anthropic
LLM_PROVIDER=anthropic
LLM_MODEL=claude-3-5-sonnet-20241022
ANTHROPIC_API_KEY=...

# Use Ollama (local)
LLM_PROVIDER=ollama
LLM_MODEL=llama3.2
```

---