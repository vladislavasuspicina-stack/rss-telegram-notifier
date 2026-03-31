from __future__ import annotations

from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree
from urllib import request

from rrs.models import Post, build_content_hash


class RSSParser:
    """Download and parse RSS or Atom feeds into normalized posts."""

    def __init__(self, *, feed_url: str, timeout_seconds: int = 15) -> None:
        self.feed_url = feed_url
        self.timeout_seconds = timeout_seconds

    def fetch_posts(self) -> list[Post]:
        xml_payload = self._download_feed()
        posts = self._parse_feed(xml_payload)
        return sorted(posts, key=lambda post: post.published_at)

    def _download_feed(self) -> bytes:
        with request.urlopen(self.feed_url, timeout=self.timeout_seconds) as response:
            return response.read()

    def _parse_feed(self, xml_payload: bytes) -> list[Post]:
        root = ElementTree.fromstring(xml_payload)
        items = root.findall(".//channel/item")
        if not items:
            items = root.findall(".//{*}entry")

        posts: list[Post] = []
        for item in items:
            title = self._extract_text(item, "title", default="Untitled post")
            link = self._extract_link(item)
            published_at = self._extract_published_at(item)
            summary = (
                self._extract_text(item, "description")
                or self._extract_text(item, "{*}summary")
                or self._extract_text(item, "{*}content")
            )
            content_hash = build_content_hash(
                title=title,
                link=link,
                published_at=published_at,
                summary=summary,
            )
            posts.append(
                Post(
                    title=title,
                    link=link,
                    published_at=published_at,
                    content_hash=content_hash,
                    summary=summary,
                )
            )
        return posts

    @staticmethod
    def _extract_text(
        item: ElementTree.Element,
        tag_name: str,
        *,
        default: str = "",
    ) -> str:
        node = item.find(tag_name)
        if node is None or node.text is None:
            return default
        return node.text.strip()

    @staticmethod
    def _extract_link(item: ElementTree.Element) -> str:
        rss_link = item.find("link")
        if rss_link is not None and rss_link.text:
            return rss_link.text.strip()

        for atom_link in item.findall("{*}link"):
            href = atom_link.attrib.get("href", "").strip()
            relation = atom_link.attrib.get("rel", "alternate")
            if href and relation == "alternate":
                return href
        return ""

    def _extract_published_at(self, item: ElementTree.Element) -> datetime:
        raw_value = (
            self._extract_text(item, "pubDate")
            or self._extract_text(item, "{*}published")
            or self._extract_text(item, "{*}updated")
        )
        if not raw_value:
            return datetime.now(tz=UTC)

        try:
            return parsedate_to_datetime(raw_value).astimezone(UTC)
        except (TypeError, ValueError):
            return datetime.fromisoformat(raw_value.replace("Z", "+00:00")).astimezone(UTC)

