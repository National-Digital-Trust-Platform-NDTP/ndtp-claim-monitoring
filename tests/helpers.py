"""Shared helpers for building synthetic clusters with known spike patterns."""

from datetime import datetime, timedelta, timezone

from analysis.clustering import Claim, ClaimCluster


def make_cluster(cluster_id: int, text: str, hourly_counts: list[int]) -> ClaimCluster:
    """One claim per mention, placed in hourly buckets following `hourly_counts`."""
    start = datetime(2026, 9, 1, tzinfo=timezone.utc)
    cluster = ClaimCluster(cluster_id=cluster_id, representative_text=text)
    n = 0
    for hour, count in enumerate(hourly_counts):
        for _ in range(count):
            n += 1
            cluster.add(Claim(
                id=cluster_id * 1000 + n,
                text=text,
                source_type="news",
                url=f"https://example.com/{cluster_id}/{n}",
                published_at=(start + timedelta(hours=hour)).isoformat(),
            ))
    return cluster
