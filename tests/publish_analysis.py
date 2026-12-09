"""Compute NDTP analysis from Supabase items and save a dashboard snapshot.

Run from the repository root: python scripts/publish_analysis.py
Requires analysis/clustering.py, anomaly_detector.py, explainability.py.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from datetime import datetime, timezone

from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / '.env')

from analysis.clustering import Claim, cluster_claims
from analysis.anomaly_detector import detect_anomalies

DDL = """
CREATE TABLE IF NOT EXISTS analysis_snapshots (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    item_count INTEGER NOT NULL,
    analyzed_count INTEGER NOT NULL,
    clusters JSONB NOT NULL,
    anomalies JSONB NOT NULL,
    explanations JSONB NOT NULL,
    parameters JSONB NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_analysis_snapshots_created_at
    ON analysis_snapshots (created_at DESC);
"""


def run(limit: int, threshold: float, explain: bool):
    url = os.getenv('DATABASE_URL')
    if not url:
        raise SystemExit('Set DATABASE_URL in .env or the execution environment.')
    with psycopg.connect(url, connect_timeout=20, row_factory=dict_row) as conn:
        conn.execute(DDL)
        item_count = conn.execute('SELECT COUNT(*) AS n FROM items').fetchone()['n']
        rows = conn.execute('''
            SELECT id, text, text_translated, source_type, language, url,
                   published_at, collected_at, engagement
            FROM items
            WHERE text IS NOT NULL AND trim(text) <> ''
            ORDER BY collected_at DESC, id DESC
            LIMIT %s
        ''', (limit,)).fetchall()

        # Keep stable IDs across a run; avoid letting the SQL order dictate group assignments.
        by_language = {}
        for row in sorted(rows, key=lambda r: r['id']):
            lang = (row['language'] or 'unknown').lower()
            # For consistency, cluster original texts separately by language.
            claim = Claim(
                id=row['id'], text=row['text'], source_type=row['source_type'],
                url=row['url'] or '',
                published_at=row['published_at'] or row['collected_at'] or '',
                engagement=row['engagement'] or 0,
            )
            by_language.setdefault(lang, []).append(claim)

        all_clusters = []
        for lang, claims in sorted(by_language.items()):
            try:
                groups = cluster_claims(claims, similarity_threshold=threshold,
                                        stop_words='english' if lang == 'en' else None)
            except ValueError as exc:
                print(f'[analysis] skipping language {lang!r}: {exc}', file=sys.stderr)
                continue
            for cluster in groups:
                cluster.cluster_id = len(all_clusters)
                all_clusters.append(cluster)

        spikes = detect_anomalies(all_clusters, bucket_minutes=60, z_threshold=2.5)
        spike_by_id = {spike.cluster_id: spike for spike in spikes}
        clusters_out = []
        for cluster in sorted(all_clusters, key=lambda c: c.size(), reverse=True):
            spike = spike_by_id.get(cluster.cluster_id)
            clusters_out.append({
                'cluster_id': cluster.cluster_id,
                'representative_text': cluster.representative_text[:500],
                'size': cluster.size(),
                'sources': sorted(set(c.source_type for c in cluster.claims)),
                'total_engagement': sum(c.engagement or 0 for c in cluster.claims),
                'item_ids': [c.id for c in cluster.claims[:100]],
                'sample_claims': [{'text': c.text[:350], 'url': c.url, 'source': c.source_type} for c in cluster.claims[:5]],
                'is_spike': bool(spike),
            })
        anomalies_out = [{
            'cluster_id': s.cluster_id,
            'representative_text': s.representative_text[:500],
            'bucket_start': s.bucket_start.isoformat(),
            'bucket_count': s.bucket_count,
            'baseline_mean': s.baseline_mean,
            'baseline_std': s.baseline_std,
            'z_score': round(s.z_score, 3),
            'reason': s.reason,
        } for s in spikes]

        explanation_out = []
        if explain and spikes:
            from analysis.explainability import explain_flagged_clusters
            # LIME can be expensive. Explain up to five strongest detected spikes.
            for result in explain_flagged_clusters(all_clusters, spikes[:5],
                                                     stop_words=None, num_samples=100):
                explanation_out.append({
                    'cluster_id': result.cluster_id,
                    'statistical_reason': result.statistical_reason,
                    'top_words': result.top_words,
                    'note': result.note,
                })

        params = {'limit': limit, 'similarity_threshold': threshold,
                  'bucket_minutes': 60, 'z_threshold': 2.5,
                  'explanation_enabled': explain,
                  'languages': sorted(by_language),
                  'caveats': ['Most recent records only when item count exceeds limit',
                              'TF-IDF seed-based clusters are order-sensitive',
                              'A spike is increased mention volume, not proof of false information',
                              'Latest bucket follows latest available published timestamp']}
        conn.execute('''
            INSERT INTO analysis_snapshots
                (item_count, analyzed_count, clusters, anomalies, explanations, parameters)
            VALUES (%s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb)
        ''', (item_count, len(rows), json.dumps(clusters_out), json.dumps(anomalies_out),
              json.dumps(explanation_out), json.dumps(params)))
        conn.commit()
        print(f'[analysis] saved snapshot: {item_count} database items, '
              f'{len(rows)} analyzed, {len(clusters_out)} clusters, {len(spikes)} spikes.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--limit', type=int, default=1000)
    parser.add_argument('--threshold', type=float, default=.45)
    parser.add_argument('--explain', action='store_true', help='Run LIME for up to 5 strongest spikes')
    args = parser.parse_args()
    if args.limit < 1 or not (0 < args.threshold <= 1):
        parser.error('limit must be positive and threshold must be in (0, 1]')
    run(args.limit, args.threshold, args.explain)
