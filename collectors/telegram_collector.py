"""
Collects messages from public Telegram channels via Telegram's own public
preview pages (https://t.me/s/<channel>): no bot token, no login.

Bonus over RSS: these pages expose view counts, a free engagement signal.

The CSS selectors below (tgme_widget_message, ...) match Telegram's public
preview markup. If a run returns 0 items for a channel that clearly has
posts, Telegram may have changed its markup and the selectors need updating.
"""

from __future__ import annotations

from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://t.me/s/{channel}"
HEADERS = {"User-Agent": "Mozilla/5.0 (research project: ndtp-claim-monitoring)"}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_views(views_text: str | None) -> int:
    """Telegram shows views like '1.11K', '2.5M' or '709'. Normalise to int."""
    if not views_text:
        return 0
    s = views_text.strip().upper()
    try:
        if s.endswith("K"):
            return int(float(s[:-1]) * 1_000)
        if s.endswith("M"):
            return int(float(s[:-1]) * 1_000_000)
        return int(s)
    except ValueError:
        return 0


def _parse_channel_html(html: str, channel: str, language: str) -> list[dict]:
    """Parse a preview page into unified items (separate from fetching, so it is testable offline)."""
    soup = BeautifulSoup(html, "html.parser")
    items = []
    for message in soup.select("div.tgme_widget_message"):
        post_ref = message.get("data-post")  # "channelname/12345"
        if not post_ref:
            continue

        text_div = message.select_one("div.tgme_widget_message_text")
        text = text_div.get_text(separator=" ", strip=True) if text_div else ""
        if not text:
            continue  # media-only post without caption

        time_tag = message.select_one("time.time")
        published_at = time_tag.get("datetime") if time_tag else _now_iso()

        views_span = message.select_one("span.tgme_widget_message_views")
        views_text = views_span.get_text() if views_span else None

        items.append(
            {
                "source_type": "telegram",
                "source_name": channel,
                "language": language,
                "text": text,
                "url": f"https://t.me/{post_ref}",
                "author": channel,
                "published_at": published_at,
                "collected_at": _now_iso(),
                "engagement": _parse_views(views_text),
                "raw": {"post_ref": post_ref, "views_text": views_text},
            }
        )
    return items


def collect_channel(channel: str, language: str = "id") -> list[dict]:
    response = requests.get(BASE_URL.format(channel=channel), headers=HEADERS, timeout=15)
    response.raise_for_status()
    return _parse_channel_html(response.text, channel, language)


def collect_all(channels: list[str], language: str = "id") -> list[dict]:
    all_items = []
    for channel in channels:
        try:
            all_items.extend(collect_channel(channel, language=language))
        except Exception as e:
            print(f"[telegram_collector] failed on channel '{channel}': {e}")
    return all_items