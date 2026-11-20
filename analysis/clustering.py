"""
Groups near-duplicate / paraphrased claims into clusters.

TF-IDF + cosine similarity is used deliberately: no model download, fast on
a laptop, works on any language, and is a defensible baseline (Literature
Review, Sec 3). `similarity_threshold` is exposed because similarity alone
can merge claims that are related but different (e.g. differing numbers), so
that trade-off should stay an explicit, tunable decision.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass
class Claim:
    id: int
    text: str
    source_type: str
    url: str
    published_at: str
    engagement: int = 0


@dataclass
class ClaimCluster:
    cluster_id: int
    representative_text: str
    claims: list = field(default_factory=list)

    def add(self, claim: Claim):
        self.claims.append(claim)

    def size(self) -> int:
        return len(self.claims)


def cluster_claims(
    claims: list[Claim],
    similarity_threshold: float = 0.45,
    stop_words: str | list | None = "english",
) -> list[ClaimCluster]:
    """
    Greedy single-pass clustering against each cluster's seed claim. Simple
    and explainable; order-sensitive, which is acceptable for a prototype.

    stop_words: scikit-learn only ships an English list. For Indonesian pass
    None (TF-IDF still down-weights very common words) or your own list.
    """
    if not claims:
        return []

    tfidf = TfidfVectorizer(stop_words=stop_words, max_features=5000).fit_transform(
        [c.text for c in claims]
    )
    sim = cosine_similarity(tfidf)

    clusters: list[ClaimCluster] = []
    assigned = [False] * len(claims)

    for i, claim in enumerate(claims):
        if assigned[i]:
            continue
        cluster = ClaimCluster(cluster_id=len(clusters), representative_text=claim.text)
        cluster.add(claim)
        assigned[i] = True
        for j in range(i + 1, len(claims)):
            if not assigned[j] and sim[i][j] >= similarity_threshold:
                cluster.add(claims[j])
                assigned[j] = True
        clusters.append(cluster)

    return clusters


def cluster_summary(clusters: list[ClaimCluster]) -> list[dict]:
    """Human-readable summary, largest clusters first."""
    return [
        {
            "cluster_id": c.cluster_id,
            "size": c.size(),
            "representative_text": c.representative_text[:120],
            "sources": sorted({claim.source_type for claim in c.claims}),
            "total_engagement": sum(claim.engagement for claim in c.claims),
        }
        for c in sorted(clusters, key=lambda c: c.size(), reverse=True)
    ]