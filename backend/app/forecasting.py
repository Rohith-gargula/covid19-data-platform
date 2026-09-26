"""
Task 6: time-series forecasting of future infection rates.

Uses a Holt-Winters exponential smoothing model (statsmodels) — a solid,
lightweight choice for short-horizon epidemiological forecasting that
doesn't require the heavier Prophet dependency.
"""
import pandas as pd
import numpy as np
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from . import snowflake_client


def forecast_new_cases(region: str, horizon_days: int = 14) -> dict:
    df = snowflake_client.query_covid_data(region=region)
    if df.empty or len(df) < 14:
        return {"region": region, "history": [], "forecast": [], "note": "insufficient data"}

    series = df.set_index("date")["new_cases"].astype(float)
    # smooth zeros/negatives which break multiplicative models
    series = series.clip(lower=0.1)

    model = ExponentialSmoothing(
        series, trend="add", seasonal="add", seasonal_periods=7, damped_trend=True
    ).fit()
    forecast = model.forecast(horizon_days)
    forecast = forecast.clip(lower=0)

    last_date = series.index.max()
    future_dates = pd.date_range(last_date + pd.Timedelta(days=1), periods=horizon_days)

    return {
        "region": region,
        "history": [
            {"date": d.strftime("%Y-%m-%d"), "new_cases": float(v)}
            for d, v in series.tail(60).items()
        ],
        "forecast": [
            {"date": d.strftime("%Y-%m-%d"), "predicted_new_cases": round(float(v), 1)}
            for d, v in zip(future_dates, forecast)
        ],
    }
