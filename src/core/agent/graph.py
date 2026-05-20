from langgraph.graph import StateGraph, END
from ..llm_provider import LLMProvider
from ...infrastructure.jira_client import JiraClient
from ...infrastructure.slack_client import SlackClient
from .state import AgentState
from .nodes import (
    rag_query_node,
    context_check_node,
    generate_summary_node,
    generate_description_node,
    generate_rca_node,
    merge_analysis_node,
    jira_create_node,
)


def _needs_more_context(state: AgentState) -> list[str]:
    if state["needs_more_context"]:
        return ["ask_user"]
    return ["generate_summary", "generate_description", "generate_rca"]


def build_graph(retriever, llm_provider: LLMProvider, jira: JiraClient, slack: SlackClient):
    graph = StateGraph(AgentState)

    graph.add_node("rag_query",     rag_query_node(retriever, slack))
    graph.add_node("context_check", context_check_node(slack))
    graph.add_node("generate_summary",     generate_summary_node(llm_provider))
    graph.add_node("generate_description", generate_description_node(llm_provider))
    graph.add_node("generate_rca",         generate_rca_node(llm_provider))
 
    graph.add_node("merge_analysis",       merge_analysis_node(slack))
    graph.add_node("jira_create",          jira_create_node(jira, slack))
 

    graph.set_entry_point("rag_query")
    graph.add_edge("rag_query", "context_check")
    graph.add_conditional_edges(
        "context_check",
        _needs_more_context,
        {
            "ask_user":            END,
            "generate_summary":    "generate_summary",
            "generate_description":"generate_description",
            "generate_rca":        "generate_rca",
        },
    )
 
    # fan-in: all three must complete before merge
    graph.add_edge("generate_summary",     "merge_analysis")
    graph.add_edge("generate_description", "merge_analysis")
    graph.add_edge("generate_rca",         "merge_analysis")
 
    graph.add_edge("merge_analysis", "jira_create")
    graph.add_edge("jira_create",    END)

    return graph.compile()