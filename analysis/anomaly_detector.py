"""
Detects sudden spikes in how often a claim cluster is mentioned.

Volume/residual-based approach recommended in the Literature Review
(Sec 2.1, 2.3): bucket a cluster's mentions into a time series, build a
baseline (mean + std) from its own earlier history, and flag the latest
bucket when its z-score is high. Language-agnostic: only timestamps are used.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class SpikeResult:
    cluster_id: int
    representative_text: str
    bucket_start: pd.Timestamp
    bucket_count: int
    baseline_mean: float
    baseline_std: float
    z_score: float
    is_spike: bool
    reason: str  # human-readable statistical explanation


def build_time_series(cluster, bucket_minutes: int = 60) -> pd.Series:
    """Mentions per time bucket. Empty buckets are kept as 0 (silence is information)."""
    timestamps = []
    for claim in cluster.claims:
        try:
            timestamps.append(pd.to_datetime(claim.published_at, utc=True))
        except (ValueError, TypeError):
            continue  # skip unparseable timestamps instead of failing the cluster
    if not timestamps:
        return pd.Series(dtype=int)
    series = pd.Series(1, index=pd.DatetimeIndex(timestamps))
    return series.resample(f"{bucket_minutes}min").sum()


def detect_spike(
    time_series: pd.Series,
    z_threshold: float = 2.5,
    min_history_buckets: int = 3,
) -> SpikeResult | None:
    """
    Compare the latest bucket against the baseline of all earlier buckets.
    Returns None when there is not enough history: better to say "not enough
    data" than to output a meaningless z-score.
    """
    if len(time_series) < min_history_buckets + 1:
        return None

    *history, latest = time_series.tolist()
    mean = float(np.mean(history))
    # Floor on std so a single mention in a quiet cluster is not a "huge" spike.
    # This is a tunable design choice to revisit once real data exists.
    std = max(float(np.std(history)), 0.5)

    z = (latest - mean) / std
    is_spike = z >= z_threshold
    reason = (
        f"Latest bucket has {latest} mentions vs. a baseline of {mean:.1f} \u00b1 {std:.1f} "
        f"(z={z:.2f}). "
        + ("This is a significant deviation from recent activity." if is_spike
           else "This is within normal variation for this cluster.")
    )
    return SpikeResult(
        cluster_id=-1,
        representative_text="",
        bucket_start=time_series.index[-1],
        bucket_count=int(latest),
        baseline_mean=mean,
        baseline_std=std,
        z_score=float(z),
        is_spike=is_spike,
        reason=reason,
    )


def detect_anomalies(clusters, bucket_minutes: int = 60, z_threshold: float = 2.5) -> list[SpikeResult]:
    """Run spike detection on every cluster; return only the spiking ones, strongest first."""
    results = []
    for cluster in clusters:
        result = detect_spike(build_time_series(cluster, bucket_minutes), z_threshold=z_threshold)
        if result is None:
            continue
        result.cluster_id = cluster.cluster_id
        result.representative_text = cluster.representative_text
        if result.is_spike:
            results.append(result)
    return sorted(results, key=lambda r: r.z_score, reverse=True)