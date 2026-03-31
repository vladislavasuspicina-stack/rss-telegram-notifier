from __future__ import annotations

from urllib.error import HTTPError, URLError

from rrs.notifier import Notifier
from rrs.parser import RSSParser
from rrs.storage import Storage


class RSSMonitorService:
    """Coordinate parsing, deduplication, and notification delivery."""

    def __init__(
        self,
        *,
        parser: RSSParser,
        storage: Storage,
        notifier: Notifier,
    ) -> None:
        self.parser = parser
        self.storage = storage
        self.notifier = notifier

    def sync_once(self) -> int:
        print("Starting synchronization cycle")
        sent_count = 0

        try:
            posts = self.parser.fetch_posts()
        except (HTTPError, URLError, ValueError) as exc:
            print(f"Feed synchronization failed: {exc}")
            return 0

        for post in posts:
            is_new = self.storage.reserve_post(post)
            if not is_new:
                print(f"Skipping duplicate post: {post.title}")
                continue

            delivery_succeeded = self.notifier.send_post(post)
            if delivery_succeeded:
                self.storage.mark_sent(post.content_hash)
                sent_count += 1
            else:
                self.storage.mark_failed(post.content_hash)

        print("Synchronization cycle completed")
        return sent_count
