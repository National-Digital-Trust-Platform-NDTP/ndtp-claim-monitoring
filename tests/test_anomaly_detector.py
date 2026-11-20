"""
Proves the spike detector works on synthetic data with a known spike.
Run from the repo root:   python -m tests.test_anomaly_detector
"""

from analysis.anomaly_detector import build_time_series, detect_anomalies, detect_spike
from tests.helpers import make_cluster


def test_genuine_spike_is_flagged():
    c = make_cluster(1, "fabricated election result claim", [2, 3, 1, 2, 2, 3, 2, 1, 2, 25])
    result = detect_spike(build_time_series(c))
    assert result.is_spike, "genuine spike was not detected"


def test_normal_activity_is_not_flagged():
    c = make_cluster(2, "ordinary recurring news topic", [3, 2, 4, 3, 2, 3, 4, 2, 3, 3])
    result = detect_spike(build_time_series(c))
    assert not result.is_spike, "normal variation was flagged as a spike"


def test_insufficient_history_returns_none():
    c = make_cluster(3, "brand new claim", [1, 4])
    assert detect_spike(build_time_series(c)) is None


def test_pipeline_flags_only_the_spike():
    clusters = [
        make_cluster(1, "fabricated election result claim", [2, 3, 1, 2, 2, 3, 2, 1, 2, 25]),
        make_cluster(2, "ordinary recurring news topic", [3, 2, 4, 3, 2, 3, 4, 2, 3, 3]),
        make_cluster(3, "brand new claim", [1, 4]),
    ]
    flagged = detect_anomalies(clusters)
    assert [f.cluster_id for f in flagged] == [1]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"PASSED  {name}")
    print("ALL TESTS PASSED")
