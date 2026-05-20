import logging
import asyncio
from fastapi import APIRouter, Request, HTTPException

from ..config import get_settings
from ..infrastructure.slack_client import SlackClient
from ..infrastructure.jira_client import JiraClient
from ..infrastructure.vectorstore import ChromaVectorStore
from ..infrastructure.llm_factory import build_llm_provider
from ..core.embeddings import VoyageEmbeddingProvider
from ..core.llm_provider import LLMProvider
from ..core.agent.state import AgentState
from ..core.agent.graph import build_graph

logger = logging.getLogger(__name__)
router = APIRouter()

# key: thread_ts → paused AgentState waiting for clarification
_pending: dict[str, AgentState] = {}


def _build_deps():
    settings = get_settings()
    slack = SlackClient(settings)
    jira = JiraClient(settings)
    embeddings = VoyageEmbeddingProvider(
        api_key=settings.voyage_api_key,
        model=settings.voyage_model,
    )
    store = ChromaVectorStore(
        collection_name=settings.chroma_collection_name,
        persist_directory=settings.chroma_persist_directory,
        embeddings=embeddings,
    )
    llm_provider: LLMProvider = build_llm_provider(settings)
    graph = build_graph(
        retriever=store.as_retriever(),
        llm_provider=llm_provider,
        jira=jira,
        slack=slack,
    )
    return slack, graph


slack_client, agent_graph = _build_deps()


async def _run_graph(state: AgentState) -> None:
    loop = asyncio.get_event_loop()
    result: AgentState = await loop.run_in_executor(
        None, lambda: agent_graph.invoke(state)
    )
    if result.get("needs_more_context"):
        _pending[state["thread_ts"]] = result


@router.post("/slack/events")
async def slack_events(request: Request):
    body = await request.body()
    timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
    signature = request.headers.get("X-Slack-Signature", "")

    if not slack_client.verify_signature(body, timestamp, signature):
        raise HTTPException(status_code=401, detail="Invalid signature")

    payload = await request.json()

    # Slack URL verification handshake
    if payload.get("type") == "url_verification":
        return {"challenge": payload["challenge"]}

    event = payload.get("event", {})
    event_type = event.get("type")
    bot_id = event.get("bot_id")

    # Ignore messages from bots (including ourselves)
    if bot_id:
        return {"ok": True}

    channel = event.get("channel")
    thread_ts = event.get("thread_ts") or event.get("ts")
    text: str = event.get("text", "").strip()

    # Strip bot mention (<@UXXXXXXXX>)
    import re
    text = re.sub(r"<@[A-Z0-9]+>", "", text).strip()

    if not text:
        return {"ok": True}

    # Clarification reply — resume paused graph
    if event_type == "message" and thread_ts in _pending:
        paused_state = _pending.pop(thread_ts)
        resumed_state: AgentState = {
            **paused_state,
            "clarification_reply": text,
            "needs_more_context": False,
        }
        asyncio.create_task(_run_graph(resumed_state))
        return {"ok": True}

    # Fresh app_mention — start new graph run
    if event_type == "app_mention":
        initial_state: AgentState = {
            "issue_text": text,
            "channel_id": channel,
            "thread_ts": thread_ts,
            "retrieved_chunks": [],
            "rca": None,
            "jira_ticket_url": None,
            "needs_more_context": False,
            "clarification_reply": None,
        }
        asyncio.create_task(_run_graph(initial_state))
        return {"ok": True}

    return {"ok": True}