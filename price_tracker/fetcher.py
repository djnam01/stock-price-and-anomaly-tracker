"""
fetcher.py
~~~~~~~~~~

Responsible for getting price history for a given ticker symbol.

Primary source: Yahoo Finance via the `yfinance` package (free, no API
key required).

Because network access isn't always available (CI environments,
offline demos, sandboxed grading, etc.), this module also supports:
  - loading price history from a local CSV file
  - generating synthetic-but-realistic price data for demos/tests

This keeps the rest of the pipeline (storage, anomaly detection,
forecasting) fully testable without hitting the network.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional

import pandas as pd


@dataclass
class PricePoint:
    ticker: str
    date: str  # ISO format YYYY-MM-DD
    close: float


class FetchError(Exception):
    """Raised when price data cannot be retrieved from any source."""


def fetch_from_yfinance(ticker: str, period: str = "6mo") -> List[PricePoint]:
    """
    Fetch historical daily closing prices using yfinance.

    Requires network access and the `yfinance` package. Raises
    FetchError if the data can't be retrieved (bad ticker, no network,
    package missing, etc.) so callers can fall back gracefully.
    """
    try:
        import yfinance as yf
    except ImportError as exc:
        raise FetchError(
            "yfinance is not installed. Run: pip install yfinance"
        ) from exc

    try:
        data = yf.Ticker(ticker).history(period=period)
    except Exception as exc:  # network errors, bad ticker, etc.
        raise FetchError(f"Could not fetch data for '{ticker}': {exc}") from exc

    if data is None or data.empty:
        raise FetchError(f"No data returned for ticker '{ticker}'.")

    points = [
        PricePoint(ticker=ticker, date=idx.strftime("%Y-%m-%d"), close=round(float(row["Close"]), 4))
        for idx, row in data.iterrows()
    ]
    return points


def fetch_from_csv(path: str, ticker: Optional[str] = None) -> List[PricePoint]:
    """
    Load price history from a CSV file with columns: date, close
    (optionally a 'ticker' column too). Useful for offline demos or
    when you've exported data from elsewhere.
    """
    csv_path = Path(path)
    if not csv_path.exists():
        raise FetchError(f"CSV file not found: {path}")

    df = pd.read_csv(csv_path)
    required = {"date", "close"}
    if not required.issubset(set(c.lower() for c in df.columns)):
        raise FetchError(f"CSV must contain columns: {required}")

    df.columns = [c.lower() for c in df.columns]
    inferred_ticker = ticker or (df["ticker"].iloc[0] if "ticker" in df.columns else "UNKNOWN")

    return [
        PricePoint(ticker=inferred_ticker, date=str(row["date"]), close=round(float(row["close"]), 4))
        for _, row in df.iterrows()
    ]


def generate_synthetic(
    ticker: str = "DEMO",
    days: int = 180,
    start_price: float = 100.0,
    volatility: float = 0.02,
    seed: Optional[int] = 42,
    anomaly_on_day: Optional[int] = None,
    anomaly_magnitude: float = 0.25,
) -> List[PricePoint]:
    """
    Generate a synthetic-but-plausible daily closing price series
    using a simple random walk. Optionally injects one artificial
    anomaly (a sudden jump/drop) so the anomaly detector has
    something to find in demos and tests.

    This requires no network access at all.
    """
    rng = random.Random(seed)
    price = start_price
    today = datetime.today()
    points: List[PricePoint] = []

    for i in range(days):
        day = today - timedelta(days=(days - i))
        daily_return = rng.gauss(0, volatility)

        if anomaly_on_day is not None and i == anomaly_on_day:
            # Inject a sudden spike or drop
            direction = rng.choice([-1, 1])
            daily_return += direction * anomaly_magnitude

        price = max(0.01, price * (1 + daily_return))
        points.append(PricePoint(ticker=ticker, date=day.strftime("%Y-%m-%d"), close=round(price, 4)))

    return points


def fetch_prices(
    ticker: str,
    period: str = "6mo",
    csv_path: Optional[str] = None,
    use_synthetic: bool = False,
) -> List[PricePoint]:
    """
    Unified entry point. Tries, in order:
      1. explicit CSV path (if given)
      2. synthetic data (if explicitly requested)
      3. yfinance (live data)
      4. synthetic data as a last-resort fallback, with a warning printed

    This means the CLI/demo never hard-fails just because there's no
    network connection.
    """
    if csv_path:
        return fetch_from_csv(csv_path, ticker=ticker)

    if use_synthetic:
        return generate_synthetic(ticker=ticker)

    try:
        return fetch_from_yfinance(ticker, period=period)
    except FetchError as exc:
        print(f"[fetcher] Warning: live fetch failed ({exc}). Falling back to synthetic data.")
        return generate_synthetic(ticker=ticker)
