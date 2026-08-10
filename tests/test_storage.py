import os
import tempfile

from price_tracker.fetcher import PricePoint
from price_tracker.storage import PriceStore


def test_save_and_load_round_trip():
    with tempfile.TemporaryDirectory() as tmp:
        db_path = os.path.join(tmp, "test.db")
        points = [
            PricePoint(ticker="TST", date="2026-01-01", close=100.0),
            PricePoint(ticker="TST", date="2026-01-02", close=101.5),
        ]
        with PriceStore(db_path) as store:
            written = store.save(points)
            assert written == 2

            loaded = store.load("TST")
            assert len(loaded) == 2
            assert loaded[0].date == "2026-01-01"
            assert loaded[1].close == 101.5


def test_upsert_updates_existing_row():
    with tempfile.TemporaryDirectory() as tmp:
        db_path = os.path.join(tmp, "test.db")
        with PriceStore(db_path) as store:
            store.save([PricePoint(ticker="TST", date="2026-01-01", close=100.0)])
            store.save([PricePoint(ticker="TST", date="2026-01-01", close=999.0)])

            loaded = store.load("TST")
            assert len(loaded) == 1
            assert loaded[0].close == 999.0


def test_tickers_lists_distinct_symbols():
    with tempfile.TemporaryDirectory() as tmp:
        db_path = os.path.join(tmp, "test.db")
        with PriceStore(db_path) as store:
            store.save([PricePoint(ticker="AAA", date="2026-01-01", close=1.0)])
            store.save([PricePoint(ticker="BBB", date="2026-01-01", close=2.0)])

            assert store.tickers() == ["AAA", "BBB"]


def test_empty_save_returns_zero():
    with tempfile.TemporaryDirectory() as tmp:
        db_path = os.path.join(tmp, "test.db")
        with PriceStore(db_path) as store:
            assert store.save([]) == 0
