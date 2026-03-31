from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class DeliveryStatus(str, Enum):
    RESERVED = "reserved"
    SENT = "sent"
    FAILED = "failed"


class Post(BaseModel):
    """Normalized RSS item used across parser, storage, and notifier."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str
    link: str
    published_at: datetime
    content_hash: str = Field(min_length=64, max_length=64)
    summary: str = ""


class StoredPost(Post):
    """Persisted post with delivery metadata."""

    id: int | None = None
    delivery_status: DeliveryStatus = DeliveryStatus.RESERVED
    created_at: datetime | None = None
    sent_at: datetime | None = None


def build_content_hash(
    *,
    title: str,
    link: str,
    published_at: datetime,
    summary: str = "",
) -> str:
    """Build a deterministic SHA-256 hash for deduplication."""

    normalized_timestamp = published_at.astimezone(UTC).isoformat()
    payload = "||".join(
        [
            title.strip().lower(),
            link.strip().lower(),
            normalized_timestamp,
            summary.strip().lower(),
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

