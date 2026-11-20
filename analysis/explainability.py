"""
Explains WHY a claim cluster was flagged, using LIME (Literature Review, Sec 4).

The spike detector is statistical (z-scores over time), so it has no text
model for LIME to inspect. To explain the content side, we train a small
surrogate classifier that answers: "does this claim belong to a currently
spiking cluster?" (TF-IDF + logistic regression), then ask LIME which words
push a claim towards that "spiking" class.

Each flagged cluster therefore gets two complementary explanations:
  1. statistical : the z-score reason from anomaly_detector (WHEN/HOW MUCH)
  2. content     : LIME word weights from this module (WHAT it is about)

Honest limitation: the surrogate learns what distinguishes spiking-cluster
claims from the rest of the current dataset, so it surfaces the distinctive
topic words of a spike, not a verdict on truth. Explanations are also only as
good as the dataset is large; treat them as a triage aid for a human.
"""

from dataclasses import dataclass

from lime.lime_text import LimeTextExplainer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

SPIKING, NORMAL = 1, 0


@dataclass
class ClusterExplanation:
    cluster_id: int
    representative_text: str
    statistical_reason: str
    top_words: list  # [(word, weight)], positive weight = pushes towards "spiking"
    note: str = ""


def _train_surrogate(texts: list[str], labels: list[int], stop_words):
    model = make_pipeline(
        TfidfVectorizer(stop_words=stop_words, max_features=5000),
        LogisticRegression(class_weight="balanced", max_iter=1000),
    )
    model.fit(texts, labels)
    return model


def explain_flagged_clusters(
    all_clusters,
    flagged,
    stop_words="english",
    num_features: int = 6,
    num_samples: int = 500,
) -> list[ClusterExplanation]:
    """
    all_clusters: every ClaimCluster (defines the dataset the surrogate learns from)
    flagged:      SpikeResult list from anomaly_detector.detect_anomalies()
    """
    if not flagged:
        return []

    flagged_ids = {f.cluster_id for f in flagged}
    texts, labels = [], []
    for cluster in all_clusters:
        label = SPIKING if cluster.cluster_id in flagged_ids else NORMAL
        for claim in cluster.claims:
            texts.append(claim.text)
            labels.append(label)

    if len(set(labels)) < 2:
        # Everything is flagged (or nothing is): there is no contrast to learn from.
        return [
            ClusterExplanation(
                f.cluster_id, f.representative_text, f.reason, [],
                note="No non-spiking claims to contrast against, so no content explanation.",
            )
            for f in flagged
        ]

    model = _train_surrogate(texts, labels, stop_words)
    explainer = LimeTextExplainer(class_names=["normal", "spiking"], random_state=42)

    explanations = []
    for f in flagged:
        exp = explainer.explain_instance(
            f.representative_text,
            model.predict_proba,
            num_features=num_features,
            num_samples=num_samples,
            labels=(SPIKING,),
        )
        top_words = sorted(exp.as_list(label=SPIKING), key=lambda wv: abs(wv[1]), reverse=True)
        explanations.append(
            ClusterExplanation(f.cluster_id, f.representative_text, f.reason, top_words)
        )
    return explanations


def format_explanation(e: ClusterExplanation) -> str:
    """Plain-language rendering aimed at a fact-checker, not a data scientist."""
    lines = [
        f"Cluster {e.cluster_id}: {e.representative_text[:90]}",
        f"  When/how much : {e.statistical_reason}",
    ]
    if e.top_words:
        pushing = [f"{w} ({v:+.2f})" for w, v in e.top_words if v > 0]
        lines.append("  Words most associated with this spike: " + (", ".join(pushing) or "none"))
    if e.note:
        lines.append(f"  Note: {e.note}")
    return "\n".join(lines)
