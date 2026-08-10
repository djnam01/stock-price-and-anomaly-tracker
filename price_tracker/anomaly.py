"""
anomaly.py
~~~~~~~~~~

Flags unusual price movements using a rolling z-score on daily
returns. This is intentionally a simple, explainable statistical
method (rather than a black-box model) — it's fast, requires no
training data, and is easy to justify in an interview:

    1. Compute daily % returns.
    2. Compute a rolling mean/std of those returns over a trailing
       window.
    3. For each day, compute how many standard deviations its return
       is from the recent rolling mean (the z-score).
    4. Flag any day whose |z-score| exceeds a threshold as an anomaly.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from .fetcher import PricePoint


@dataclass
class AnomalyResult:
    date: str
    close: float
    daily_return: float
    z_score: float
    is_anomaly: bool


def compute_daily_returns(points: List[PricePoint]) -> List[float]:
    """Return day-over-day percentage returns; first day has return 0.0."""
    returns = [0.0]
    for prev, curr in zip(points, points[1:]):
        if prev.close == 0:
            returns.append(0.0)
        else:
            returns.append((curr.close - prev.close) / prev.close)
    return returns


def detect_anomalies(
    points: List[PricePoint],
    window: int = 20,
    z_threshold: float = 2.5,
) -> List[AnomalyResult]:
    """
    Detect anomalous days in a price series.

    Args:
        points: chronologically ordered price history for one ticker.
        window: number of trailing days used to compute the rolling
            mean/std of returns. Days before `window` history exists
            are never flagged (not enough context yet).
        z_threshold: how many standard deviations away from the
            rolling mean a return must be to count as an anomaly.
            2.5-3.0 is a reasonable default for daily equity returns.

    Returns:
        One AnomalyResult per input point, in the same order.
    """
    if len(points) < 2:
        return [
            AnomalyResult(date=p.date, close=p.close, daily_return=0.0, z_score=0.0, is_anomaly=False)
            for p in points
        ]

    returns = compute_daily_returns(points)
    results: List[AnomalyResult] = []

    for i, (point, ret) in enumerate(zip(points, returns)):
        window_start = max(0, i - window)
        history = returns[window_start:i]  # strictly prior days only

        if len(history) < max(5, window // 4):
            # Not enough history yet to judge — never a false positive.
            results.append(AnomalyResult(point.date, point.close, ret, 0.0, False))
            continue

        mean = sum(history) / len(history)
        variance = sum((r - mean) ** 2 for r in history) / len(history)
        std = variance ** 0.5

        z = 0.0 if std == 0 else (ret - mean) / std
        is_anomaly = abs(z) >= z_threshold

        results.append(AnomalyResult(point.date, point.close, ret, round(z, 3), is_anomaly))

    return results


def summarize_anomalies(results: List[AnomalyResult]) -> List[AnomalyResult]:
    """Convenience filter: return only the flagged anomalies."""
    return [r for r in results if r.is_anomaly]
