import os
from typing import Optional

from app.core.logging import logger


class SlackService:
    """Service for sending Slack notifications via slack_sdk."""

    def __init__(self):
        self._client = None
        self._channel = os.getenv("SLACK_CHANNEL_ID", "#aria-notifications")
        token = os.getenv("SLACK_BOT_TOKEN")
        if token:
            try:
                from slack_sdk.web.async_client import AsyncWebClient
                self._client = AsyncWebClient(token=token)
                logger.info("slack_service_initialized")
            except ImportError:
                logger.warning("slack_service_unavailable", reason="slack_sdk not installed")
        else:
            logger.warning("slack_service_unavailable", reason="SLACK_BOT_TOKEN not set")

    async def notify_recruiter(self, message: str, blocks: Optional[list] = None) -> dict:
        """Send a plain message (or rich blocks) to the recruiter channel."""
        if not self._client:
            logger.info("slack_notification_skipped", message=message[:80])
            return {"ok": False, "reason": "no_client"}
        try:
            kwargs = {
                "channel": self._channel,
                "text": message,
            }
            if blocks:
                kwargs["blocks"] = blocks
            response = await self._client.chat_postMessage(**kwargs)
            return {"ok": response.get("ok", False)}
        except Exception as e:
            logger.error("slack_notify_failed", error=str(e))
            return {"ok": False, "error": str(e)}

    async def notify_candidate_reply(
        self,
        candidate_name: str,
        job_title: str,
        reply_preview: str,
    ) -> dict:
        """Notify recruiters when a candidate replies to an outreach message."""
        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f":speech_balloon: *New Reply from {candidate_name}*\nRe: *{job_title}*",
                },
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"_{reply_preview[:200]}{'...' if len(reply_preview) > 200 else ''}_",
                },
            },
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "View in ARIA"},
                        "style": "primary",
                        "url": f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/outreach",
                        "action_id": "view_outreach",
                    },
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "Reply"},
                        "url": f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/outreach",
                        "action_id": "reply_candidate",
                    },
                ],
            },
        ]
        return await self.notify_recruiter(
            message=f"New reply from {candidate_name} regarding {job_title}",
            blocks=blocks,
        )

    async def notify_new_top_match(
        self,
        candidate_name: str,
        score: float,
        job_title: str,
    ) -> dict:
        """Notify when ARIA finds a high-scoring candidate match."""
        score_emoji = ":star:" if score >= 90 else ":thumbsup:"
        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f"{score_emoji} *New Top Match Found!*\n"
                        f"*{candidate_name}* scored *{score:.0f}/100* for *{job_title}*"
                    ),
                },
            },
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "View Candidate"},
                        "style": "primary",
                        "url": f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/discovery",
                        "action_id": "view_candidate",
                    },
                ],
            },
        ]
        return await self.notify_recruiter(
            message=f"Top match: {candidate_name} scored {score:.0f}/100 for {job_title}",
            blocks=blocks,
        )


slack_service = SlackService()
