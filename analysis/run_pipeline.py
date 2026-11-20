"""
End-to-end pipeline on real scraped data:
    claims.db -> clustering -> spike detection -> explanations

Usage (from the repo root):
    python -m analysis.run_pipeline
    python -m analysis.run_pipeline --language id
    python -m analysis.run_pipeline --bucket-minutes 30 --z-threshold 2.0
"""

from __future__ import annotations

import argparse
import sqlite3

import config
from analysis.anomaly_detector import detect_anomalies
from analysis.clustering import Claim, cluster_claims, cluster_summary
from analysis.explainability import explain_flagged_clusters, format_explanation


def load_claims(db_path: str, language: str | None = None) -> list[Claim]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    query = "SELECT id, text, source_type, url, published_at, engagement FROM items"
    params: tuple = ()
    if language:
        query += " WHERE language = ?"
        params = (language,)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [
        Claim(r["id"], r["text"], r["source_type"], r["url"], r["published_at"], r["engagement"] or 0)
        for r in rows
    ]


def main():
    p = argparse.ArgumentParser(description="Cluster, detect spikes, explain")
    p.add_argument("--db", default=config.DB_PATH)
    p.add_argument("--language", default=None, help="filter to 'id' or 'en'")
    p.add_argument("--similarity-threshold", type=float, default=0.45)
    p.add_argument("--bucket-minutes", type=int, default=60)
    p.add_argument("--z-threshold", type=float, default=2.5)
    args = p.parse_args()

    print(f"[pipeline] loading claims from {args.db}" + (f" (language={args.language})" if args.language else ""))
    claims = load_claims(args.db, args.language)
    print(f"[pipeline] {len(claims)} claims loaded")
    if not claims:
        print("[pipeline] nothing to do. Run: python main.py --sources news")
        return

    stop_words = "english" if (args.language or "en") == "en" else None

    clusters = cluster_claims(claims, args.similarity_threshold, stop_words)
    print(f"[pipeline] {len(clusters)} clusters from {len(claims)} claims")
    print("\n--- Largest clusters ---")
    for c in cluster_summary(clusters)[:5]:
        print(f"  [{c['size']} claims] {c['representative_text']}")

    flagged = detect_anomalies(clusters, args.bucket_minutes, args.z_threshold)
    print(f"\n--- {len(flagged)} cluster(s) flagged as spiking ---")
    if not flagged:
        print("  None yet. Expected on a young dataset: each cluster needs enough")
        print("  history to build a baseline. Keep collecting and re-run.")
        return

    for e in explain_flagged_clusters(clusters, flagged, stop_words):
        print("\n" + format_explanation(e))


if __name__ == "__main__":
    main()