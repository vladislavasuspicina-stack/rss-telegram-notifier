from __future__ import annotations

import json
from urllib import parse, request
from urllib.error import HTTPError, URLError

from rrs.models import Post


class Notifier:
    """Send Telegram notifications for new posts."""

    def __init__(
        self,
        *,
        bot_token: str,
        chat_id: str,
        timeout_seconds: int = 15,
        dry_run: bool = True,
    ) -> None:
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.timeout_seconds = timeout_seconds
        self.dry_run = dry_run

    def send_post(self, post: Post) -> bool:
        """Send or print a notification for a single post."""

        message = self._format_message(post)

        if self.dry_run or not self.bot_token or not self.chat_id:
            print(f"[DRY RUN] Notification for: {post.title}")
            print(message)
            return True

        payload = parse.urlencode(
            {
                "chat_id": self.chat_id,
                "text": message,
                "disable_web_page_preview": False,
            }
        ).encode("utf-8")
        endpoint = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        http_request = request.Request(endpoint, data=payload, method="POST")

        try:
            with request.urlopen(http_request, timeout=self.timeout_seconds) as response:
                response_payload = json.loads(response.read().decode("utf-8"))
                return bool(response_payload.get("ok"))
        except (HTTPError, URLError) as exc:
            print(f"Telegram notification failed: {exc}")
            return False

    @staticmethod
    def _format_message(post: Post) -> str:
        published_at = post.published_at.isoformat()
        return (
            f"New post\n"
            f"Title: {post.title}\n"
            f"Published: {published_at}\n"
            f"Link: {post.link}"
        )

