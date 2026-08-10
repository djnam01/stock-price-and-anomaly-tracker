"""
cli.py
~~~~~~

Command-line entry point.

Examples:
    # Track a real ticker (needs network + yfinance)
    python -m price_tracker.cli track AAPL

    # Run entirely offline with generated demo data
    python -m price_tracker.cli track DEMO --synthetic

    # Load history from a CSV instead of the network
    python -m price_tracker.cli track MYSTOCK --csv data/mystock.csv

    # Tune sensitivity / forecast horizon
    python -m price_tracker.cli track AAPL --z-threshold 3.0 --forecast-days 7
"""

from __future__ import annotations

import argparse
import sys

from .alert import ConsoleAlerter, format_anomaly_alert
from .anomaly import detect_anomalies, summarize_anomalies
from .fetcher import fetch_prices
from .forecast import forecast_next_days
from .storage import PriceStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="price_tracker",
        description="Track asset prices, detect anomalies, and forecast near-term movement.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    track = sub.add_parser("track", help="Fetch, store, analyze, and report on a ticker.")
    track.add_argument("ticker", help="Ticker symbol, e.g. AAPL, BTC-USD")
    track.add_argument("--period", default="6mo", help="History period for live fetch (default: 6mo)")
    track.add_argument("--csv", default=None, help="Load price history from this CSV instead of the network")
    track.add_argument("--synthetic", action="store_true", help="Use generated demo data (no network needed)")
    track.add_argument("--db", default="data/prices.db", help="SQLite DB path (default: data/prices.db)")
    track.add_argument("--window", type=int, default=20, help="Rolling window size for anomaly detection")
    track.add_argument("--z-threshold", type=float, default=2.5, help="Z-score threshold to flag an anomaly")
    track.add_argument("--forecast-days", type=int, default=5, help="Number of days to forecast forward")

    list_cmd = sub.add_parser("list", help="List tickers currently stored in the database.")
    list_cmd.add_argument("--db", default="data/prices.db", help="SQLite DB path")

    return parser


def run_track(args: argparse.Namespace) -> int:
    print(f"Fetching price history for {args.ticker} ...")
    points = fetch_prices(
        ticker=args.ticker,
        period=args.period,
        csv_path=args.csv,
        use_synthetic=args.synthetic,
    )

    if not points:
        print("No price data available.", file=sys.stderr)
        return 1

    with PriceStore(args.db) as store:
        written = store.save(points)
        print(f"Stored {written} price points in {args.db}")

        history = store.load(args.ticker)

    print(f"\nAnalyzing {len(history)} days of history (window={args.window}, z >= {args.z_threshold}) ...")
    results = detect_anomalies(history, window=args.window, z_threshold=args.z_threshold)
    anomalies = summarize_anomalies(results)

    if anomalies:
        alerter = ConsoleAlerter()
        alerter.send(
            subject=f"Price anomalies detected for {args.ticker}",
            body=format_anomaly_alert(args.ticker, anomalies),
        )
    else:
        print(f"No anomalies detected in the last {len(history)} days.")

    forecasts = forecast_next_days(history, horizon=args.forecast_days)
    if forecasts:
        print(f"\nForecast (next {args.forecast_days} days, simple trend projection):")
        for f in forecasts:
            print(f"  {f.date}: {f.predicted_close:.2f}")

    latest = history[-1]
    print(f"\nLatest close for {args.ticker}: {latest.close:.2f} on {latest.date}")
    return 0


def run_list(args: argparse.Namespace) -> int:
    with PriceStore(args.db) as store:
        tickers = store.tickers()

    if not tickers:
        print("No tickers stored yet. Run `track <TICKER>` first.")
    else:
        print("Stored tickers:")
        for t in tickers:
            print(f"  - {t}")
    return 0


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "track":
        return run_track(args)
    elif args.command == "list":
        return run_list(args)

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
