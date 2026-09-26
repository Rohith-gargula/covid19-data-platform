"""
Fallback data source used whenever Snowflake credentials are not configured.
Reads the bundled sample dataset into memory once and serves it the same
way `snowflake_client.py` would, so the rest of the app is agnostic to
which backend is actually serving the data.
"""
import pandas as pd
from functools import lru_cache
from . import config


@lru_cache(maxsize=1)
def load_demo_dataframe() -> pd.DataFrame:
    df = pd.read_csv(config.SAMPLE_DATA_PATH, parse_dates=["date"])
    return df


def list_regions() -> list[str]:
    df = load_demo_dataframe()
    return sorted(df["region"].unique().tolist())


def query_covid_data(region: str | None = None, date_from: str | None = None, date_to: str | None = None) -> pd.DataFrame:
    df = load_demo_dataframe()
    if region:
        df = df[df["region"] == region]
    if date_from:
        df = df[df["date"] >= pd.to_datetime(date_from)]
    if date_to:
        df = df[df["date"] <= pd.to_datetime(date_to)]
    return df.sort_values("date")
