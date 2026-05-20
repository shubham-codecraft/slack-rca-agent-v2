import logging
from ..llm_provider import LLMProvider
from ...infrastructure.slack_client import SlackClient
from ...infrastructure.jira_client import JiraClient
from .state import AgentState

logger = logging.getLogger(__name__)


def rag_query_node(retriever, slack: SlackClient):
    def node(state: AgentState) -> AgentState:
        logger.info("Starting RAG query for issue: %s", state["issue_text"])
        slack.post_message(state["channel_id"], state["thread_ts"], "🔍 Searching codebase...")
        query = state["issue_text"]
        if state.get("clarification_reply"):
            query = f"{query}\n{state['clarification_reply']}"
        docs = retriever.invoke(query)
        chunks = [doc.page_content for doc in docs]
        logger.info("RAG retrieved %d chunks", len(chunks))
        slack.post_message(state["channel_id"], state["thread_ts"], "✅ Codebase search complete.")
        return {**state, "retrieved_chunks": chunks}
    return node


def context_check_node(slack: SlackClient):
    def node(state: AgentState) -> AgentState:
        logger.info("Checking if retrieved context is sufficient")
        if not state["retrieved_chunks"]:
            slack.post_message(
                state["channel_id"], state["thread_ts"],
                "❓ I couldn't find relevant code. Could you provide more context?",
            )
            return {**state, "needs_more_context": True}
    return node


# ── PARALLEL ANALYSIS (each has single responsibility) ───────────────────────
 
def generate_summary_node(llm_provider: LLMProvider):
    def node(state: AgentState) -> AgentState:
        logger.info("Generating summary with LLM")
        summary = llm_provider.get_llm().invoke(
            f"Generate a concise Jira ticket title (max 100 chars) for this issue:\n{state['issue_text']}"
        ).content.strip()
        return {"summary": summary}
    return node
 
 
def generate_description_node(llm_provider: LLMProvider):
    def node(state: AgentState) -> AgentState:
        logger.info("Generating description with LLM")
        description = llm_provider.get_llm().invoke(
            f"Write a clear technical description of this issue for a Jira ticket:\n{state['issue_text']}"
        ).content.strip()
        return {"description": description}
    return node
 
 
def generate_rca_node(llm_provider: LLMProvider):
    def node(state: AgentState) -> AgentState:
        logger.info("Generating RCA analysis with LLM")
        code_context = "\n---\n".join(state["retrieved_chunks"])
        rca = llm_provider.get_llm().invoke(
            "You are an expert software engineer. Given the issue and relevant code, provide:\n"
            "1. Root cause\n2. Affected code\n3. Suggested fix\n\n"
            f"Issue: {state['issue_text']}\n\nCode:\n{code_context}"
        ).content.strip()
        return {"rca": rca}
    return node
 
 
# ── MERGE (fan-in barrier) ────────────────────────────────────────────────────
 
def merge_analysis_node(slack: SlackClient):
    def node(state: AgentState) -> AgentState:
        logger.info("Merging analysis results")
        slack.post_message(
            state["channel_id"], state["thread_ts"],
            "✅ Analysis complete — summary, description, and RCA ready.",
        )
        return state
    return node
 
def jira_create_node(jira: JiraClient, slack: SlackClient):
    def node(state: AgentState) -> AgentState:
        logger.info("Creating Jira ticket")
        slack.post_message(state["channel_id"], state["thread_ts"], "🎫 Creating Jira ticket...")
        issue_key, url = jira.create_ticket(
            summary=state["summary"],
            description=state["description"],
        )
        jira.add_rca_comment(issue_key, state["rca"])
        slack.post_message(
            state["channel_id"], state["thread_ts"],
            f"✅ Done! Ticket *{issue_key}* created and assigned to admin: {url}",
        )
        return {**state, "jira_ticket_url": url}
    return node