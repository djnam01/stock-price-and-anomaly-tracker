from price_tracker.anomaly import detect_anomalies, summarize_anomalies
from price_tracker.fetcher import generate_synthetic


def test_no_anomalies_in_flat_series():
    points = generate_synthetic(ticker="FLAT", days=60, volatility=0.0, seed=1)
    results = detect_anomalies(points, window=20, z_threshold=2.5)
    flagged = summarize_anomalies(results)
    assert flagged == []


def test_injected_anomaly_is_detected():
    points = generate_synthetic(
        ticker="SPIKE",
        days=60,
        volatility=0.01,
        seed=7,
        anomaly_on_day=40,
        anomaly_magnitude=0.5,
    )
    results = detect_anomalies(points, window=20, z_threshold=2.5)
    flagged = summarize_anomalies(results)

    assert len(flagged) >= 1
    flagged_dates = {r.date for r in flagged}
    assert points[40].date in flagged_dates


def test_short_series_returns_no_false_positives():
    points = generate_synthetic(ticker="SHORT", days=3, seed=3)
    results = detect_anomalies(points, window=20, z_threshold=2.5)
    assert all(not r.is_anomaly for r in results)
    assert len(results) == 3


def test_results_preserve_order_and_length():
    points = generate_synthetic(ticker="ORDER", days=30, seed=5)
    results = detect_anomalies(points)
    assert len(results) == len(points)
    assert [r.date for r in results] == [p.date for p in points]
