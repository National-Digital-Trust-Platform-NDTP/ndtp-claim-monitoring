"""
Collects headlines/summaries from news RSS feeds.
No API key needed: public feeds meant to be polled politely.
"""

from datetime import datetime, timezone

import feedparser


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _entry_time(entry) -> str:
    if getattr(entry, "published_parsed", None):
        return datetime(*entry.published_parsed[:6], tzinfo=timezone.utc).isoformat()
    return _now_iso()


def collect_feed(feed_url: str, language: str = "en") -> list[dict]:
    """Fetch one RSS/Atom feed and normalise it into the unified item shape."""
    parsed = feedparser.parse(feed_url)
    feed_name = parsed.feed.get("title", feed_url)

    items = []
    for entry in parsed.entries:
        title = entry.get("title", "").strip()
        summary = entry.get("summary", "").strip()
        text = f"{title}. {summary}".strip()
        if not text:
            continue
        items.append(
            {
                "source_type": "news",
                "source_name": feed_name,
                "language": language,
                "text": text,
                "url": entry.get("link"),
                "author": entry.get("author"),
                "published_at": _entry_time(entry),
                "collected_at": _now_iso(),
                "engagement": 0,  # RSS exposes no share counts
                "raw": dict(entry),
            }
        )
    return items


def collect_all(feed_urls: list[str], language: str = "en") -> list[dict]:
    """Fetch every feed; one failing feed never aborts the batch."""
    all_items = []
    for url in feed_urls:
        try:
            all_items.extend(collect_feed(url, language=language))
        except Exception as e:
            print(f"[news_collector] failed to fetch {url}: {e}")
    return all_items
