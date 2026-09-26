"""
Task 5: interactive visualization dashboard.

Talks to the FastAPI backend over HTTP (so the dashboard stays decoupled
from Snowflake/Mongo access entirely — all data access goes through the
cached API layer).
"""
import os
import requests
import pandas as pd
import plotly.express as px
from dash import Dash, dcc, html, Input, Output, State, ctx

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

app = Dash(__name__, title="COVID-19 Insights Platform")
server = app.server


def fetch(path, **params):
    resp = requests.get(f"{API_BASE_URL}{path}", params=params, timeout=15)
    resp.raise_for_status()
    return resp.json()


def get_regions():
    try:
        return fetch("/regions")["regions"]
    except Exception:
        return []


app.layout = html.Div(
    style={"fontFamily": "Inter, Arial, sans-serif", "maxWidth": "1100px", "margin": "0 auto", "padding": "24px"},
    children=[
        html.H1("COVID-19 Data Integration & Insights Platform"),
        html.P("Snowflake → FastAPI → Dash, with forecasting, clustering and MongoDB annotations."),
        html.Div(
            style={"display": "flex", "gap": "16px", "marginBottom": "16px"},
            children=[
                dcc.Dropdown(id="region-dropdown", options=[], placeholder="Select a region", style={"width": "300px"}),
                dcc.Input(id="forecast-days", type="number", value=14, min=7, max=60, style={"width": "100px"}),
                html.Button("Refresh", id="refresh-btn"),
            ],
        ),
        dcc.Tabs(
            [
                dcc.Tab(label="Trends", children=[dcc.Graph(id="trend-chart")]),
                dcc.Tab(label="Forecast", children=[dcc.Graph(id="forecast-chart")]),
                dcc.Tab(label="Regional Clusters", children=[dcc.Graph(id="cluster-chart")]),
                dcc.Tab(
                    label="Annotations",
                    children=[
                        html.Div(
                            style={"marginTop": "12px"},
                            children=[
                                dcc.Textarea(id="annotation-text", placeholder="Add an observation for this region...", style={"width": "100%", "height": "80px"}),
                                html.Button("Save annotation", id="save-annotation-btn", style={"marginTop": "8px"}),
                                html.Div(id="annotation-list", style={"marginTop": "16px"}),
                            ],
                        )
                    ],
                ),
            ]
        ),
    ],
)


@app.callback(Output("region-dropdown", "options"), Output("region-dropdown", "value"), Input("refresh-btn", "n_clicks"))
def load_regions(_):
    regions = get_regions()
    value = regions[0] if regions else None
    return [{"label": r, "value": r} for r in regions], value


@app.callback(Output("trend-chart", "figure"), Input("region-dropdown", "value"))
def update_trend(region):
    if not region:
        return px.line(title="Select a region")
    data = fetch("/covid-data", region=region)["data"]
    df = pd.DataFrame(data)
    fig = px.line(
        df, x="date", y=["new_cases", "new_deaths"],
        title=f"Daily new cases & deaths — {region}",
        labels={"value": "count", "date": "Date", "variable": "Metric"},
    )
    return fig


@app.callback(Output("forecast-chart", "figure"), Input("region-dropdown", "value"), Input("forecast-days", "value"))
def update_forecast(region, days):
    if not region:
        return px.line(title="Select a region")
    result = fetch("/forecast", region=region, days=days or 14)
    hist = pd.DataFrame(result.get("history", []))
    fut = pd.DataFrame(result.get("forecast", []))
    fig = px.line(title=f"New case forecast — {region}")
    if not hist.empty:
        fig.add_scatter(x=hist["date"], y=hist["new_cases"], mode="lines", name="Historical")
    if not fut.empty:
        fig.add_scatter(x=fut["date"], y=fut["predicted_new_cases"], mode="lines", name="Forecast", line=dict(dash="dash"))
    return fig


@app.callback(Output("cluster-chart", "figure"), Input("refresh-btn", "n_clicks"))
def update_clusters(_):
    result = fetch("/clusters")["clusters"]
    df = pd.DataFrame(result)
    if df.empty:
        return px.scatter(title="No cluster data")
    fig = px.scatter(
        df, x="attack_rate", y="case_fatality_rate", color=df["cluster"].astype(str),
        size="peak_new_cases_per_capita", hover_name="region",
        title="Regions clustered by spread pattern & outcomes",
        labels={"attack_rate": "Attack rate", "case_fatality_rate": "Case-fatality rate", "color": "Cluster"},
    )
    return fig


@app.callback(
    Output("annotation-list", "children"),
    Input("region-dropdown", "value"),
    Input("save-annotation-btn", "n_clicks"),
    State("annotation-text", "value"),
    prevent_initial_call=False,
)
def handle_annotations(region, n_clicks, text):
    if not region:
        return "Select a region to view annotations."
    if ctx.triggered_id == "save-annotation-btn" and text:
        requests.post(
            f"{API_BASE_URL}/annotations",
            json={"region": region, "date": pd.Timestamp.now().strftime("%Y-%m-%d"), "author": "dashboard-user", "text": text},
            timeout=10,
        )
    annotations = fetch("/annotations", region=region)["annotations"]
    if not annotations:
        return html.P("No annotations yet for this region.")
    return html.Ul([html.Li(f"{a['date']} — {a['text']}") for a in annotations])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("DASHBOARD_PORT", 8050)), debug=False)
