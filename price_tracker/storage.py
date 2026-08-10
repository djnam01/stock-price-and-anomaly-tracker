"""
storage.py
~~~~~~~~~~

Thin SQLite persistence layer for price history. Kept dependency-free
(uses the standard library `sqlite3` module) so the project has no
heavy database requirement.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List

from .fetcher import PricePoint

DEFAULT_DB_PATH = "data/prices.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS prices (
    ticker TEXT NOT NULL,
    date   TEXT NOT NULL,
    close  REAL NOT NULL,
    PRIMARY KEY (ticker, date)
);
"""


class PriceStore:
    """
    Wraps a SQLite database of (ticker, date, close) rows.

    Usage:
        with PriceStore("data/prices.db") as store:
            store.save(points)
            history = store.load("AAPL")
    """

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path)
        self._conn.execute(SCHEMA)
        self._conn.commit()

    def save(self, points: List[PricePoint]) -> int:
        """Insert or update price points. Returns number of rows written."""
        if not points:
            return 0
        rows = [(p.ticker, p.date, p.close) for p in points]
        self._conn.executemany(
            """
            INSERT INTO prices (ticker, date, close)
            VALUES (?, ?, ?)
            ON CONFLICT(ticker, date) DO UPDATE SET close = excluded.close
            """,
            rows,
        )
        self._conn.commit()
        return len(rows)

    def load(self, ticker: str) -> List[PricePoint]:
        """Return all stored price points for a ticker, ordered by date."""
        cursor = self._conn.execute(
            "SELECT ticker, date, close FROM prices WHERE ticker = ? ORDER BY date ASC",
            (ticker,),
        )
        return [PricePoint(ticker=row[0], date=row[1], close=row[2]) for row in cursor.fetchall()]

    def tickers(self) -> List[str]:
        """Return the list of distinct tickers currently stored."""
        cursor = self._conn.execute("SELECT DISTINCT ticker FROM prices ORDER BY ticker ASC")
        return [row[0] for row in cursor.fetchall()]

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "PriceStore":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
