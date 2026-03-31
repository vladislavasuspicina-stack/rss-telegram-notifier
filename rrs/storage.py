from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from rrs.models import Post


class Storage:
    """Persist posts and deduplication state in SQLite."""

    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path

    def initialize(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS posts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    link TEXT NOT NULL,
                    published_at TEXT NOT NULL,
                    summary TEXT NOT NULL DEFAULT '',
                    content_hash TEXT NOT NULL UNIQUE,
                    delivery_status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    sent_at TEXT
                )
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_posts_published_at
                ON posts (published_at)
                """
            )
            connection.commit()

    def reserve_post(self, post: Post) -> bool:
        """Reserve a post before sending to guarantee deduplication on restart."""

        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO posts (
                    title,
                    link,
                    published_at,
                    summary,
                    content_hash,
                    delivery_status,
                    created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    post.title,
                    post.link,
                    post.published_at.astimezone(UTC).isoformat(),
                    post.summary,
                    post.content_hash,
                    "reserved",
                    datetime.now(tz=UTC).isoformat(),
                ),
            )
            connection.commit()
            return cursor.rowcount == 1

    def mark_sent(self, content_hash: str) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE posts
                SET delivery_status = ?, sent_at = ?
                WHERE content_hash = ?
                """,
                ("sent", datetime.now(tz=UTC).isoformat(), content_hash),
            )
            connection.commit()

    def mark_failed(self, content_hash: str) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE posts
                SET delivery_status = ?
                WHERE content_hash = ?
                """,
                ("failed", content_hash),
            )
            connection.commit()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection
