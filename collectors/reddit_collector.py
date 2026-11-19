"""
Collects posts from subreddits via Reddit's official API (PRAW).

Setup:
  1. Create an app at https://www.reddit.com/prefs/apps (type: "script")
  2. Copy .env.example to .env and fill in:
       REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USER_AGENT
"""

import os
from datetime import datetime, timezone

import praw


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_client() -> praw.Reddit:
    client_id = os.environ.get("REDDIT_CLIENT_ID")
    client_secret = os.environ.get("REDDIT_CLIENT_SECRET")
    user_agent = os.environ.get("REDDIT_USER_AGENT", "ndtp-claim-monitoring/0.1")

    if not client_id or not client_secret:
        raise RuntimeError(
            "Missing REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET. "
            "Copy .env.example to .env and fill them in."
        )
    return praw.Reddit(client_id=client_id, client_secret=client_secret, user_agent=user_agent)


def collect_subreddit(reddit, subreddit_name: str, limit: int = 50, language: str = "en") -> list[dict]:
    """Pull the newest posts from one subreddit into the unified item shape."""
    items = []
    for post in reddit.subreddit(subreddit_name).new(limit=limit):
        text = (post.title or "").strip()
        if post.selftext:
            text += ". " + post.selftext.strip()[:500]  # cap long self-posts

        items.append(
            {
                "source_type": "reddit",
                "source_name": f"r/{subreddit_name}",
                "language": language,
                "text": text,
                "url": f"https://www.reddit.com{post.permalink}",
                "author": str(post.author) if post.author else None,
                "published_at": datetime.fromtimestamp(post.created_utc, tz=timezone.utc).isoformat(),
                "collected_at": _now_iso(),
                "engagement": post.score + post.num_comments,
                "raw": {
                    "score": post.score,
                    "num_comments": post.num_comments,
                    "upvote_ratio": post.upvote_ratio,
                },
            }
        )
    return items


def collect_all(subreddit_names: list[str], limit: int = 50, language: str = "en") -> list[dict]:
    reddit = _get_client()
    all_items = []
    for name in subreddit_names:
        try:
            all_items.extend(collect_subreddit(reddit, name, limit, language=language))
        except Exception as e:
            print(f"[reddit_collector] failed on r/{name}: {e}")
    return all_items
