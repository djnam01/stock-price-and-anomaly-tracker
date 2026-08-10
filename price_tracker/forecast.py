"""
forecast.py
~~~~~~~~~~~

A deliberately lightweight forecaster: fits a simple linear
regression (least squares, no external ML dependency required) over
the trailing `window` days of closing prices and projects forward
`horizon` days.

This is not meant to be a state-of-the-art forecaster — it's meant to
be small, dependency-free, fast, and easy to explain end-to-end,
which is exactly what makes it a good demo/resume piece. Swapping in
`statsmodels` ARIMA or `prophet` later is a natural "next step" to
mention in an interview.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List

from .fetcher import PricePoint


@dataclass
class ForecastPoint:
    date: str
    predicted_close: float


def _linear_regression(x: List[float], y: List[float]) -> tuple[float, float]:
    """Return (slope, intercept) for the least-squares line fit to (x, y)."""
    n = len(x)
    mean_x = sum(x) / n
    mean_y = sum(y) / n

    numerator = sum((xi - mean_x) * (yi - mean_y) for xi, yi in zip(x, y))
    denominator = sum((xi - mean_x) ** 2 for xi in x)

    slope = 0.0 if denominator == 0 else numerator / denominator
    intercept = mean_y - slope * mean_x
    return slope, intercept


def forecast_next_days(
    points: List[PricePoint],
    window: int = 30,
    horizon: int = 5,
) -> List[ForecastPoint]:
    """
    Predict the next `horizon` days of closing prices using a linear
    fit over the last `window` days of history.

    Args:
        points: chronologically ordered price history.
        window: how many trailing days of data to fit the trend on.
        horizon: how many future days to project.

    Returns:
        List of ForecastPoint, one per future day.
    """
    if len(points) < 2:
        return []

    recent = points[-window:] if len(points) > window else points
    x = list(range(len(recent)))
    y = [p.close for p in recent]

    slope, intercept = _linear_regression(x, y)

    last_date = datetime.strptime(points[-1].date, "%Y-%m-%d")
    forecasts = []
    for step in range(1, horizon + 1):
        future_x = len(recent) - 1 + step
        predicted = max(0.01, slope * future_x + intercept)
        future_date = (last_date + timedelta(days=step)).strftime("%Y-%m-%d")
        forecasts.append(ForecastPoint(date=future_date, predicted_close=round(predicted, 4)))

    return forecasts
