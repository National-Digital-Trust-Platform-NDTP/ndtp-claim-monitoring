"""One-time import of local claims.db into Supabase. Idempotent for non-null URLs.

Usage: DATABASE_URL=... python scripts/migrate_sqlite.py data/claims.db
Do not commit the database or DATABASE_URL.
"""
import os
import sqlite3
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

sys.path.insert(0, str(Path(__file__).resolve().parent))
from storage import COLUMNS, init_db


def main():
    if not os.environ.get("DATABASE_URL"):
        raise SystemExit("DATABASE_URL must be set before migrating.")
    local_db = Path(sys.argv[1] if len(sys.argv) > 1 else "data/claims.db")
    if not local_db.is_file():
        raise SystemExit(f"SQLite file not found: {local_db}")
    init_db(str(local_db))
    with sqlite3.connect(f"file:{local_db.resolve()}?mode=ro", uri=True) as source:
        source.row_factory = sqlite3.Row
        all_rows = source.execute("SELECT " + ", ".join(COLUMNS) + " FROM items").fetchall()
    placeholders = ", ".join(["%s"] * len(COLUMNS))
    sql = (f"INSERT INTO items ({', '.join(COLUMNS)}) VALUES ({placeholders}) "
           "ON CONFLICT (url) DO NOTHING")
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=15) as target:
        with target.cursor() as cur:
            for record in all_rows:
                cur.execute(sql, tuple(record[c] for c in COLUMNS))
        target.commit()
        cloud_count = target.execute("SELECT COUNT(*) FROM items").fetchone()[0]
    print(f"Source rows: {len(all_rows)}; PostgreSQL total rows after import: {cloud_count}")
    print("Note: rows with NULL URLs are not deduplicated. Avoid running migration twice if such rows exist.")


if __name__ == "__main__":
    main()
