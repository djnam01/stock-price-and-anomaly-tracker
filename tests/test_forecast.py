from price_tracker.fetcher import PricePoint
from price_tracker.forecast import forecast_next_days


def make_linear_series(days=30, start=100.0, step=1.0):
    points = []
    for i in range(days):
        date = f"2026-01-{i + 1:02d}" if i < 31 else f"2026-02-{i - 30:02d}"
        points.append(PricePoint(ticker="LIN", date=date, close=start + i * step))
    return points


def test_forecast_continues_linear_trend():
    points = make_linear_series(days=20, start=100.0, step=2.0)
    forecasts = forecast_next_days(points, window=20, horizon=3)

    assert len(forecasts) == 3
    # Since the series is perfectly linear with slope 2, forecasts should
    # continue the trend closely.
    last_close = points[-1].close
    assert forecasts[0].predicted_close > last_close
    assert forecasts[1].predicted_close > forecasts[0].predicted_close


def test_forecast_empty_for_insufficient_data():
    points = [make_linear_series(days=1)[0]]
    forecasts = forecast_next_days(points)
    assert forecasts == []


def test_forecast_dates_are_sequential():
    points = make_linear_series(days=10)
    forecasts = forecast_next_days(points, horizon=5)
    dates = [f.date for f in forecasts]
    assert dates == sorted(dates)
    assert len(dates) == 5
