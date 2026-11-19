"""
Checks that LIME explanations surface the distinctive words of a spiking cluster.
Run from the repo root:   python -m tests.test_explainability
"""

from analysis.anomaly_detector import detect_anomalies
from analysis.explainability import explain_flagged_clusters, format_explanation
from tests.helpers import make_cluster


def build_scenario():
    return [
        make_cluster(1, "fake election ballots found burned in warehouse", [2, 3, 1, 2, 2, 3, 2, 1, 2, 25]),
        make_cluster(2, "city council approves new bicycle lanes downtown", [3, 2, 4, 3, 2, 3, 4, 2, 3, 3]),
        make_cluster(3, "local football team wins weekend match", [2, 3, 3, 2, 4, 2, 3, 3, 2, 3]),
    ]


def test_spiking_cluster_words_are_surfaced():
    clusters = build_scenario()
    flagged = detect_anomalies(clusters)
    assert len(flagged) == 1

    explanations = explain_flagged_clusters(clusters, flagged)
    assert len(explanations) == 1
    words = {w for w, v in explanations[0].top_words if v > 0}
    assert words & {"fake", "election", "ballots", "burned", "warehouse", "found"}, words
    print(format_explanation(explanations[0]))


def test_no_flags_means_no_explanations():
    clusters = build_scenario()[1:]
    assert explain_flagged_clusters(clusters, []) == []


if __name__ == "__main__":
    test_spiking_cluster_words_are_surfaced()
    print("PASSED  test_spiking_cluster_words_are_surfaced")
    test_no_flags_means_no_explanations()
    print("PASSED  test_no_flags_means_no_explanations")
    print("ALL TESTS PASSED")
