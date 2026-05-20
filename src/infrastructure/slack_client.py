import hmac
import hashlib
import time
import logging
import httpx

from ..config import Settings

logger = logging.getLogger(__name__)


class SlackClient:

    def __init__(self, settings: Settings):
        self.bot_token = settings.slack_bot_token
        self.signing_secret = settings.slack_signing_secret

    def verify_signature(self, body: bytes, timestamp: str, signature: str) -> bool:
        if abs(time.time() - float(timestamp)) > 300:
            return False
        base = f"v0:{timestamp}:{body.decode()}"
        expected = "v0=" + hmac.new(
            self.signing_secret.encode(),
            base.encode(),
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, signature)

    def post_message(self, channel: str, thread_ts: str, text: str) -> None:
        resp = httpx.post(
            "https://slack.com/api/chat.postMessage",
            headers={"Authorization": f"Bearer {self.bot_token}"},
            json={"channel": channel, "thread_ts": thread_ts, "text": text},
            timeout=10,
        )
        data = resp.json()
        if not data.get("ok"):
            logger.warning("Slack post failed: %s", data.get("error"))