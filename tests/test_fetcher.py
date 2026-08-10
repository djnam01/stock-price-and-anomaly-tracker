import tempfile
import os

from price_tracker.fetcher import generate_synthetic, fetch_from_csv, fetch_prices


def test_generate_synthetic_length_and_ticker():
    points = generate_synthetic(ticker="ABC", days=50, seed=1)
    assert len(points) == 50
    assert all(p.ticker == "ABC" for p in points)
    assert all(p.close > 0 for p in points)


def test_generate_synthetic_is_deterministic_with_seed():
    a = generate_synthetic(ticker="ABC", days=30, seed=99)
    b = generate_synthetic(ticker="ABC", days=30, seed=99)
    assert [p.close for p in a] == [p.close for p in b]


def test_fetch_from_csv_round_trip():
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = os.path.join(tmp, "prices.csv")
        with open(csv_path, "w") as f:
            f.write("date,close\n2026-01-01,100.0\n2026-01-02,101.0\n")

        points = fetch_from_csv(csv_path, ticker="CSVTEST")
        assert len(points) == 2
        assert points[0].ticker == "CSVTEST"
        assert points[1].close == 101.0


def test_fetch_prices_uses_synthetic_when_requested():
    points = fetch_prices(ticker="XYZ", use_synthetic=True)
    assert len(points) > 0
    assert all(p.ticker == "XYZ" for p in points)
