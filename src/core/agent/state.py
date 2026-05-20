from typing import Optional, Annotated
from typing_extensions import TypedDict

def _keep_last(a, b):
    return b

class AgentState(TypedDict):
    issue_text: str
    channel_id: str
    thread_ts: str
    retrieved_chunks: list[str]
    summary:     Annotated[Optional[str], _keep_last]
    description: Annotated[Optional[str], _keep_last]
    rca:         Annotated[Optional[str], _keep_last]
    jira_ticket_url: Optional[str]
    needs_more_context: bool
    clarification_reply: Optional[str]