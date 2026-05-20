import logging
import httpx
from base64 import b64encode
from ..config import Settings

logger = logging.getLogger(__name__)


class JiraClient:

    def __init__(self, settings: Settings):
        self.base_url = settings.jira_base_url.rstrip("/")
        self.project_key = settings.jira_project_key
        self.issue_type = settings.jira_issue_type
        self.admin_user = settings.effective_jira_user
        self.headers = {
            "Authorization": "Basic " + b64encode(
                f"{settings.effective_jira_user}:{settings.jira_api_token}".encode()
            ).decode(),
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _adf_text(self, text: str) -> dict:
        """Wrap plain text in Atlassian Document Format."""
        return {
            "type": "doc", "version": 1,
            "content": [{"type": "paragraph", "content": [{"type": "text", "text": text}]}],
        }

    def create_ticket(self, summary: str, description: str) -> str:
        payload = {
            "fields": {
                "project":     {"key": self.project_key},
                "summary":     summary,
                "description": self._adf_text(description),
                "issuetype":   {"name": self.issue_type},
                "assignee":    {"name": self.admin_user},
            }
        }
        resp = httpx.post(
            f"{self.base_url}/rest/api/3/issue",
            headers=self.headers, json=payload, timeout=15,
        )
        resp.raise_for_status()
        key = resp.json()["key"]
        url = f"{self.base_url}/browse/{key}"
        logger.info("Jira ticket created: %s", url)
        return key, url

    def add_rca_comment(self, issue_key: str, rca: str) -> None:
        payload = {"body": self._adf_text(f"*RCA Analysis*\n\n{rca}")}
        resp = httpx.post(
            f"{self.base_url}/rest/api/3/issue/{issue_key}/comment",
            headers=self.headers, json=payload, timeout=15,
        )
        resp.raise_for_status()
        logger.info("RCA comment added to %s", issue_key)