import pytest

from eval.metrics import binary_metrics, confusion, latency_stats, percentile


def test_confusion_counts():
    assert confusion([1, 1, 0, 0, 1], [1, 0, 0, 1, 1]) == {"tp": 2, "fp": 1, "tn": 1, "fn": 1}


def test_binary_metrics_values():
    m = binary_metrics([1, 1, 0, 0, 1], [1, 0, 0, 1, 1])
    assert m["precision"] == pytest.approx(2 / 3)
    assert m["recall"] == pytest.approx(2 / 3)
    assert m["f1"] == pytest.approx(2 / 3)
    assert m["false_positive_rate"] == pytest.approx(0.5)
    assert m["accuracy"] == pytest.approx(0.6)


def test_no_positive_predictions_is_zero_not_error():
    m = binary_metrics([1, 0], [0, 0])
    assert m["precision"] == 0.0 and m["recall"] == 0.0 and m["f1"] == 0.0


def test_mismatched_lengths_raise():
    with pytest.raises(ValueError):
        confusion([1], [1, 0])


def test_bad_label_raises():
    with pytest.raises(ValueError):
        confusion([2], [1])


def test_percentile_nearest_rank():
    vals = list(range(1, 101))
    assert percentile(vals, 50) == 50
    assert percentile(vals, 95) == 95
    assert percentile([7], 95) == 7


def test_latency_stats():
    s = latency_stats([10, 20, 30, 40])
    assert s["mean_ms"] == 25 and s["p50_ms"] == 20 and s["max_ms"] == 40 and s["n"] == 4
