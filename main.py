"""
Entry point for data collection. Runs the chosen collectors and stores
everything in data/claims.db using one unified schema.

Usage (from the repo root):
    python main.py                                   # every source
    python main.py --sources news indonesian_news    # no credentials needed
    python main.py --sources telegram reddit
"""

import argparse
import sys
import time
from datetime import datetime

import config
from collectors import news_collector, reddit_collector, telegram_collector
from storage import count_items, init_db, insert_item


def run_news():
    print(f"[main] collecting {len(config.NEWS_FEEDS)} English news feeds...")
    return news_collector.collect_all(config.NEWS_FEEDS, language="en")


def run_indonesian_news():
    print(f"[main] collecting {len(config.INDONESIAN_NEWS_FEEDS)} Indonesian-language feeds...")
    items = news_collector.collect_all(config.INDONESIAN_NEWS_FEEDS, language="id")
    print(f"[main] collecting {len(config.INDONESIAN_NEWS_FEEDS_EN)} Indonesian-coverage English feeds...")
    items += news_collector.collect_all(config.INDONESIAN_NEWS_FEEDS_EN, language="en")
    return items


def run_reddit():
    print(f"[main] collecting {len(config.SUBREDDITS)} subreddits...")
    items = reddit_collector.collect_all(config.SUBREDDITS, limit=config.REDDIT_POST_LIMIT, language="en")
    print(f"[main] collecting {len(config.INDONESIAN_SUBREDDITS)} Indonesian subreddits...")
    items += reddit_collector.collect_all(config.INDONESIAN_SUBREDDITS, limit=config.REDDIT_POST_LIMIT, language="id")
    return items


def run_telegram():
    print(f"[main] collecting {len(config.TELEGRAM_CHANNELS)} Telegram channels...")
    return telegram_collector.collect_all(config.TELEGRAM_CHANNELS, language="id")


RUNNERS = {
    "news": run_news,
    "indonesian_news": run_indonesian_news,
    "reddit": run_reddit,
    "telegram": run_telegram,
}


def run_once(sources):
    """One full collection round over the chosen sources."""
    init_db(config.DB_PATH)
    total_new = total_seen = 0

    for source in sources:
        try:
            items = RUNNERS[source]()
        except Exception as e:
            print(f"[main] skipping '{source}': {e}", file=sys.stderr)
            continue

        new_here = 0
        for item in items:
            total_seen += 1
            if insert_item(config.DB_PATH, item):
                total_new += 1
                new_here += 1
        print(f"[main] {source}: {len(items)} fetched, {new_here} new")

    print(f"[main] round done. {total_new} new / {total_seen} fetched. "
          f"Database holds {count_items(config.DB_PATH)} items ({config.DB_PATH})")


def main():
    parser = argparse.ArgumentParser(description="Multi-source claim collector")
    parser.add_argument("--sources", nargs="+", choices=list(RUNNERS), default=list(RUNNERS))
    parser.add_argument(
        "--every", type=float, default=None, metavar="MINUTES",
        help="repeat the collection every N minutes until stopped with Ctrl+C",
    )
    args = parser.parse_args()

    if args.every is None:
        run_once(args.sources)
        return

    print(f"[main] collecting every {args.every:g} minutes. Press Ctrl+C to stop.")
    try:
        while True:
            print(f"\n[main] === round started {datetime.now():%Y-%m-%d %H:%M:%S} ===")
            run_once(args.sources)
            print(f"[main] sleeping {args.every:g} minutes...")
            time.sleep(args.every * 60)
    except KeyboardInterrupt:
        print("\n[main] stopped by user.")


if __name__ == "__main__":
    main()