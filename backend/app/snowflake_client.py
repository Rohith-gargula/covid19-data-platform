"""
Thin wrapper around `snowflake-connector-python`.

Handles:
 - Task 1: connecting against the Marketplace COVID-19 share
 - Task 2: EDA-style queries (see sql/02_eda_queries.sql)
 - Task 9: MATCH_RECOGNIZE pattern queries (see sql/03_match_recognize.sql)

Falls back transparently to `demo_data.py` when no credentials are set,
so the rest of the codebase never needs to know which mode it's in.
"""
import pandas as pd
from . import config, demo_data

_connection = None


def _get_connection():
    """Lazily create (and cache) a Snowflake connection."""
    global _connection
    if _connection is not None:
        return _connection

    import snowflake.connector  # imported lazily; not required in demo mode

    _connection = snowflake.connector.connect(
        account=config.SNOWFLAKE_ACCOUNT,
        user=config.SNOWFLAKE_USER,
        password=config.SNOWFLAKE_PASSWORD,
        warehouse=config.SNOWFLAKE_WAREHOUSE,
        database=config.SNOWFLAKE_DATABASE,
        schema=config.SNOWFLAKE_SCHEMA,
        role=config.SNOWFLAKE_ROLE,
    )
    return _connection


def run_query(sql: str, params: dict | None = None) -> pd.DataFrame:
    """Run a raw SQL query against Snowflake and return a DataFrame."""
    if config.USE_DEMO_SNOWFLAKE:
        raise RuntimeError(
            "run_query() called with no Snowflake credentials configured. "
            "Use the region/date-filtered helper functions instead, which "
            "fall back to demo data automatically."
        )
    conn = _get_connection()
    cur = conn.cursor()
    try:
        cur.execute(sql, params or {})
        columns = [c[0] for c in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=columns)
    finally:
        cur.close()


def list_regions() -> list[str]:
    if config.USE_DEMO_SNOWFLAKE:
        return demo_data.list_regions()
    df = run_query("SELECT DISTINCT REGION FROM COVID_DATA ORDER BY REGION")
    return df["REGION"].tolist()


def query_covid_data(region: str | None = None, date_from: str | None = None, date_to: str | None = None) -> pd.DataFrame:
    if config.USE_DEMO_SNOWFLAKE:
        return demo_data.query_covid_data(region, date_from, date_to)

    clauses, params = [], {}
    if region:
        clauses.append("REGION = %(region)s")
        params["region"] = region
    if date_from:
        clauses.append("DATE >= %(date_from)s")
        params["date_from"] = date_from
    if date_to:
        clauses.append("DATE <= %(date_to)s")
        params["date_to"] = date_to
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"SELECT * FROM COVID_DATA {where} ORDER BY DATE"
    return run_query(sql, params)


def detect_surges(region: str) -> pd.DataFrame:
    """
    Task 9: pattern recognition on the case-count time series using
    Snowflake's MATCH_RECOGNIZE (see sql/03_match_recognize.sql for the
    full annotated query). In demo mode, approximates the same pattern
    (3+ consecutive days of >20% case growth) in pandas.
    """
    if config.USE_DEMO_SNOWFLAKE:
        df = demo_data.query_covid_data(region=region).copy()
        df["pct_change"] = df["new_cases"].pct_change()
        df["is_surge_day"] = df["pct_change"] > 0.20
        df["surge_run"] = (
            df["is_surge_day"] != df["is_surge_day"].shift()
        ).cumsum()
        surges = (
            df[df["is_surge_day"]]
            .groupby("surge_run")
            .agg(start_date=("date", "min"), end_date=("date", "max"), days=("date", "count"))
            .reset_index(drop=True)
        )
        return surges[surges["days"] >= 3]

    with open(config.BASE_DIR / "sql" / "03_match_recognize.sql") as f:
        sql = f.read()
    return run_query(sql, {"region": region})
