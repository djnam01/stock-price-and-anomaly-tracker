# Price Tracker & Anomaly Detector

A small, practical Python tool that tracks asset prices (stocks, crypto, or any
time series you can export to CSV), stores the history locally, flags
statistically unusual price movements, and produces a short-term forecast.

## Project structure

```
price-tracker/
├── price_tracker/
│   ├── __init__.py
│   ├── fetcher.py     # get price data (live, CSV, or synthetic)
│   ├── storage.py      # SQLite persistence
│   ├── anomaly.py      # rolling z-score anomaly detection
│   ├── forecast.py     # simple linear-trend forecaster
│   ├── alert.py         # console/email alert backends
│   └── cli.py            # command-line entry point
├── tests/                  # pytest suite covering each module
├── data/
│   └── sample_prices.csv   # example CSV for offline demo
├── .github/workflows/tests.yml  # CI: runs the test suite on push/PR
├── requirements.txt
├── pyproject.toml
└── README.md
```

## Installation

```bash
git clone <url>
cd price-tracker
python -m venv venv
source venv/Scripts/activate
pip install -r requirements.txt
```

## Usage

### Fully offline demo (no network, no API key)

```bash
python -m price_tracker.cli track DEMO --synthetic
```

This generates a realistic random-walk price series with one injected
anomaly, stores it in 'data/prices.db', detects the anomaly, and prints a
short forecast.

### Using the bundled sample CSV

```bash
python -m price_tracker.cli track SAMPLE --csv data/sample_prices.csv
```

### Tracking a real ticker (needs network + 'yfinance')

```bash
python -m price_tracker.cli track AAPL
python -m price_tracker.cli track BTC-USD --period 1y
```

### Tuning sensitivity and forecast horizon

```bash
python -m price_tracker.cli track AAPL --window 30 --z-threshold 3.0 --forecast-days 7
```

### Listing what's already stored

```bash
python -m price_tracker.cli list
```

### Example output

```
Fetching price history for SAMPLE ...
Stored 20 price points in data/prices.db

Analyzing 20 days of history (window=20, z >= 2.5) ...

[ALERT] Price anomalies detected for SAMPLE
-------------------------------------------
1 anomaly(ies) detected for SAMPLE:

  - 2026-01-16: close=122.40  return=+14.29%  z-score=+3.87  (spike)

Forecast (next 5 days, simple trend projection):
  2026-01-21: 122.87
  2026-01-22: 123.68
  2026-01-23: 124.50
  2026-01-24: 125.31
  2026-01-25: 126.13

Latest close for SAMPLE: 123.10 on 2026-01-20
```

## Running the tests

```bash
pip install pytest
pytest -v
```

All tests run fully offline (no network calls), since they use the
synthetic data generator and in-memory/temp-file SQLite databases.

## How the anomaly detection works

1. Compute day-over-day percentage returns.
2. For each day, compute the mean and standard deviation of returns over the
   preceding 'window' days (default: 20).
3. Compute a z-score: how many standard deviations that day's return is from
   the recent rolling mean.
4. Flag the day if '|z-score| >= z_threshold' (default: 2.5).

This is intentionally a simple, explainable statistical method rather than a
black-box model; it needs no training data, runs instantly, and is easy to
justify and extend (e.g. swap in an isolation forest or a proper time-series
model).

---

## License

This project is released under the MIT License.

Feel free to use it for personal or commercial projects.