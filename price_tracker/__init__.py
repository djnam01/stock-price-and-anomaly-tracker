"""
price_tracker
~~~~~~~~~~~~~

A small, practical toolkit for tracking asset prices over time,
storing history locally, and flagging statistically unusual
price movements (anomalies).

Modules:
    fetcher   - pulls historical/current price data (yfinance-backed,
                with an offline CSV fallback so the project can be
                demoed without network access)
    storage   - persists price history to a local SQLite database
    anomaly   - rolling z-score based anomaly detection
    forecast  - lightweight next-day price forecast (linear regression
                over a trailing window)
    alert     - pluggable alert backends (console, email stub)
    cli       - command line entry point tying it all together
"""

__version__ = "0.1.0"
