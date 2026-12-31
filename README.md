# COVID-19 Data Integration, Analysis & Visualization Platform

![COVID project cover](https://raw.githubusercontent.com/Rohith-gargula/Rohith-gargula/main/gallery/COVID-cover.svg)


An end-to-end data engineering platform that integrates structured COVID-19
epidemiological data from **Snowflake**, supplementary semi-structured data
from **MongoDB**, exposes it through a cached **FastAPI** backend, and
visualizes it on an interactive **Dash/Plotly** dashboard — with time-series
forecasting, regional clustering, and SQL pattern recognition
(`MATCH_RECOGNIZE`) baked in.

> Built as the capstone project for the Accenture Modern Data Engineering
> Bootcamp (2026).

<details>
<summary>Architecture</summary>

![Architecture](docs/architecture.png)

</details>

## Why this project

Raw COVID-19 case counts don't tell you much on their own. This platform
answers questions like:

- Which regions had the sharpest acceleration in cases, and when?
- How do demographic/economic factors correlate with mortality rate?
- Which regions behave similarly enough to be clustered together?
- What does the next 14 days of case growth look like for a given region?

## Architecture

```
                    ┌─────────────────────┐
                    │   Snowflake          │
                    │  COVID-19 dataset     │◄──── Snowflake Marketplace
                    │  (Marketplace share)  │       "COVID-19 Epidemiological Data"
                    └──────────┬───────────┘
                               │  SQL (+ MATCH_RECOGNIZE)
                               ▼
┌──────────────┐      ┌───────────────────┐      ┌──────────────────┐
│   MongoDB    │◄────►│   FastAPI backend  │◄────►│  Dash dashboard    │
│  annotations,│      │  (cache + models)  │      │  (Plotly, charts)  │
│  comments    │      └───────────────────┘      └──────────────────┘
└──────────────┘               │
                                ▼
                     forecasting.py / clustering.py
                     (statsmodels + scikit-learn)
```

Every component is containerized (`docker-compose.yml`) so the whole stack
comes up with one command on any machine — your laptop, a bootcamp
supervisor's VM, or a cloud instance.

## Repo layout

```
covid19-data-platform/
├── backend/                 # FastAPI service
│   ├── app/
│   │   ├── main.py          # API routes (Task 4)
│   │   ├── config.py        # env-driven settings
│   │   ├── snowflake_client.py
│   │   ├── mongo_client.py
│   │   ├── cache.py         # TTL cache (Task 8)
│   │   ├── forecasting.py   # Task 6
│   │   ├── clustering.py    # Task 6 bonus
│   │   └── demo_data.py     # local fallback dataset
│   ├── Dockerfile
│   └── requirements.txt
├── dashboard/                # Dash/Plotly frontend (Task 5)
│   ├── app.py
│   ├── Dockerfile
│   └── requirements.txt
├── sql/
│   ├── 01_resource_monitor.sql    # Task 1
│   ├── 02_eda_queries.sql         # Task 2
│   └── 03_match_recognize.sql     # Task 9
├── data/
│   └── sample_covid_data.csv      # demo-mode fallback data
├── docs/
│   ├── mongo_schema.md            # Task 3
│   └── architecture.png
├── docker-compose.yml
├── .env.example
└── README.md
```

## Quick start (demo mode — no Snowflake/Mongo account needed)

The backend automatically falls back to a bundled synthetic sample dataset
(`data/sample_covid_data.csv`) whenever Snowflake credentials aren't set, so
you (or a grader) can run the whole thing immediately:

```bash
git clone https://github.com/<your-username>/covid19-data-platform.git
cd covid19-data-platform
cp .env.example .env
docker compose up --build
```

Then open:

- Dashboard: http://localhost:8050
- API docs (Swagger): http://localhost:8000/docs

## Running against real Snowflake + MongoDB

1. Create a free [Snowflake trial account](https://signup.snowflake.com/)
   (AWS, Stockholm / `eu-central-1`).
2. In Snowsight, go to **Data Products → Marketplace**, search
   **"COVID-19 Epidemiological Data"**, and get the free share.
3. Create a MongoDB instance (Atlas free tier works) for the
   annotations/comments collection described in `docs/mongo_schema.md`.
4. Fill in `.env` with your credentials (see `.env.example`):

```
SNOWFLAKE_ACCOUNT=xxxxx-xxxxx
SNOWFLAKE_USER=...
SNOWFLAKE_PASSWORD=...
SNOWFLAKE_WAREHOUSE=COMPUTE_WH
SNOWFLAKE_DATABASE=COVID19_EPIDEMIOLOGICAL_DATA
SNOWFLAKE_SCHEMA=PUBLIC
MONGO_URI=mongodb+srv://...
```

5. `docker compose up --build` — the backend detects real credentials and
   switches out of demo mode automatically (`USE_DEMO_DATA` flips to
   `false` in `backend/app/config.py`).

## API endpoints (Task 4)

| Method | Path                          | Description                                   |
|--------|-------------------------------|------------------------------------------------|
| GET    | `/regions`                    | List available regions/countries              |
| GET    | `/covid-data?region=&from=&to=` | Query Snowflake case/death time series       |
| GET    | `/forecast?region=&days=14`   | Forecasted infection rate (Task 6)             |
| GET    | `/clusters`                   | Region clusters by spread pattern (Task 6 bonus)|
| GET    | `/annotations?region=`        | Read comments/annotations from MongoDB (Task 3)|
| POST   | `/annotations`                | Add a comment/annotation (bonus, Task 5)       |
| GET    | `/patterns/surge?region=`     | MATCH_RECOGNIZE surge detection (Task 9)       |

Responses are cached in-memory with a TTL (`backend/app/cache.py`) to satisfy
Task 8; swap in Redis by setting `CACHE_BACKEND=redis` in `.env`.

## Performance & query optimization (Task 7)

`sql/02_eda_queries.sql` and `sql/03_match_recognize.sql` use:
- Clustering keys / `QUALIFY` instead of self-joins where possible
- Result caching at the warehouse layer (Snowflake's own result cache)
- A dedicated, auto-suspending virtual warehouse sized `X-SMALL` with a
  60-second auto-suspend, defined and monitored via the resource monitor in
  `sql/01_resource_monitor.sql` (Task 1)

## Report

The write-up required by the bootcamp (implementation notes per task +
COVID-19 insights) lives outside this repo as a Word/PDF document, per the
assignment instructions — this README + inline code comments serve as the
technical appendix referenced from that report.

## License

MIT — for educational/portfolio use.
