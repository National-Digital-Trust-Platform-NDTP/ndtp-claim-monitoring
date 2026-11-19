"""
SQLite storage with one unified schema for every source (news, Reddit,
Telegram), so the analysis stage can query a single table.
"""

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    source_type     TEXT NOT NULL,       -- 'news' | 'reddit' | 'telegram'
    source_name     TEXT,                -- feed title / subreddit / channel
    language        TEXT DEFAULT 'en',   -- ISO 639-1, e.g. 'en', 'id'
    text            TEXT NOT NULL,       -- headline+summary, post, or message
    text_translated TEXT,                -- English translation (for non-English items)
    url             TEXT UNIQUE,         -- dedup key
    author          TEXT,
    published_at    TEXT,                -- ISO 8601, as reported by the source
    collected_at    TEXT NOT NULL,       -- ISO 8601, when we scraped it
    engagement      INTEGER DEFAULT 0,   -- upvotes+comments / views, best effort
    raw_json        TEXT                 -- original payload for reprocessing
);

CREATE INDEX IF NOT EXISTS idx_items_collected_at ON items(collected_at);
CREATE INDEX IF NOT EXISTS idx_items_source_type  ON items(source_type);
CREATE INDEX IF NOT EXISTS idx_items_language     ON items(language);
"""


@contextmanager
def get_conn(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        yield conn
    finally:
        conn.close()


def init_db(db_path: str):
    """Create the database file (and its folder) and the schema if missing."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with get_conn(db_path) as conn:
        conn.executescript(SCHEMA)
        conn.commit()


def insert_item(db_path: str, item: dict) -> bool:
    """Insert one item. Returns True if new, False if its url already exists."""
    with get_conn(db_path) as conn:
        try:
            conn.execute(
                """
                INSERT INTO items
                    (source_type, source_name, language, text, text_translated,
                     url, author, published_at, collected_at, engagement, raw_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item["source_type"],
                    item.get("source_name"),
                    item.get("language", "en"),
                    item["text"],
                    item.get("text_translated"),
                    item.get("url"),
                    item.get("author"),
                    item.get("published_at"),
                    item["collected_at"],
                    item.get("engagement", 0),
                    json.dumps(item.get("raw", {}), default=str),
                ),
            )
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False  # duplicate url


def count_items(db_path: str) -> int:
    with get_conn(db_path) as conn:
        return conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]


def get_untranslated_items(db_path: str, language: str) -> list[dict]:
    """Items in a given non-English language that have no translation yet."""
    with get_conn(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, text FROM items WHERE language = ? AND text_translated IS NULL",
            (language,),
        ).fetchall()
        return [dict(r) for r in rows]


def save_translation(db_path: str, item_id: int, translated_text: str):
    with get_conn(db_path) as conn:
        conn.execute(
            "UPDATE items SET text_translated = ? WHERE id = ?",
            (translated_text, item_id),
        )
        conn.commit()
