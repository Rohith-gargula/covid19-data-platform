"""
Task 6 (bonus): cluster regions by similarity in COVID-19 spread pattern
and outcomes, using KMeans over a small set of engineered features:
 - peak new-case rate per capita
 - overall case-fatality rate
 - days-to-peak from first recorded case
 - total attack rate (cumulative cases / population)
"""
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from . import snowflake_client


def _build_features() -> pd.DataFrame:
    regions = snowflake_client.list_regions()
    rows = []
    for region in regions:
        df = snowflake_client.query_covid_data(region=region).reset_index(drop=True)
        if df.empty:
            continue
        population = df["population"].iloc[0]
        peak_new_cases_per_capita = df["new_cases"].max() / population * 1e6
        total_cases = df["cumulative_cases"].iloc[-1]
        total_deaths = df["cumulative_deaths"].iloc[-1]
        cfr = (total_deaths / total_cases) if total_cases else 0
        attack_rate = total_cases / population
        days_to_peak = int(df["new_cases"].idxmax()) if len(df) else 0
        rows.append(
            {
                "region": region,
                "peak_new_cases_per_capita": peak_new_cases_per_capita,
                "case_fatality_rate": cfr,
                "attack_rate": attack_rate,
                "days_to_peak": days_to_peak,
            }
        )
    return pd.DataFrame(rows)


def cluster_regions(n_clusters: int = 3) -> list[dict]:
    features = _build_features()
    if len(features) < n_clusters:
        n_clusters = max(1, len(features))

    numeric_cols = ["peak_new_cases_per_capita", "case_fatality_rate", "attack_rate", "days_to_peak"]
    X = StandardScaler().fit_transform(features[numeric_cols])

    model = KMeans(n_clusters=n_clusters, n_init=10, random_state=42)
    features["cluster"] = model.fit_predict(X)

    return features.to_dict(orient="records")
