"""
Task 4: API layer. Queries Snowflake, interacts with MongoDB, and performs
on-the-fly processing (forecasting/clustering), with TTL caching (Task 8).

Run locally:  uvicorn app.main:app --reload
Docs:         http://localhost:8000/docs
"""
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import snowflake_client, mongo_client, forecasting, clustering
from .cache import cached

app = FastAPI(
    title="COVID-19 Data Integration & Analytics API",
    description="Backend for the COVID-19 Data Integration, Analysis and Visualization Platform.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnnotationIn(BaseModel):
    region: str
    date: str
    author: str
    text: str
    tags: list[str] = []


@app.get("/")
def root():
    return {"status": "ok", "service": "covid19-data-platform-api"}


@app.get("/regions")
@cached("regions")
def get_regions():
    return {"regions": snowflake_client.list_regions()}


@app.get("/covid-data")
@cached("covid-data")
def get_covid_data(
    region: str | None = None,
    date_from: str | None = Query(None, alias="from"),
    date_to: str | None = Query(None, alias="to"),
):
    df = snowflake_client.query_covid_data(region=region, date_from=date_from, date_to=date_to)
    if df.empty:
        raise HTTPException(status_code=404, detail="No data for given filters")
    return {"count": len(df), "data": df.to_dict(orient="records")}


@app.get("/forecast")
@cached("forecast")
def get_forecast(region: str, days: int = 14):
    return forecasting.forecast_new_cases(region=region, horizon_days=days)


@app.get("/clusters")
@cached("clusters")
def get_clusters(n_clusters: int = 3):
    return {"clusters": clustering.cluster_regions(n_clusters=n_clusters)}


@app.get("/patterns/surge")
@cached("surge")
def get_surge_patterns(region: str):
    df = snowflake_client.detect_surges(region=region)
    return {"region": region, "surges": df.to_dict(orient="records")}


@app.get("/annotations")
def list_annotations(region: str | None = None):
    return {"annotations": mongo_client.get_annotations(region=region)}


@app.post("/annotations")
def create_annotation(payload: AnnotationIn):
    doc = mongo_client.add_annotation(
        region=payload.region,
        date=payload.date,
        author=payload.author,
        text=payload.text,
        tags=payload.tags,
    )
    return {"created": doc}
