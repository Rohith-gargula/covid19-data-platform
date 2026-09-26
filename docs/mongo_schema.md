# MongoDB Schema — Supplementary Data (Task 3)

Snowflake holds the structured, high-volume epidemiological time series.
MongoDB holds everything that's naturally document-shaped, sparse, or
user-generated: annotations, comments, and additional sourced facts that
don't fit a fixed relational schema.

## Database: `covid_supplementary`

### Collection: `annotations`

```json
{
  "_id": ObjectId("..."),
  "region": "Germany",
  "date": "2020-11-14",
  "author": "dashboard-user",
  "text": "Second national lockdown begins; expect a lag before case counts respond.",
  "tags": ["policy", "lockdown"],
  "created_at": "2026-09-27T10:15:00Z"
}
```

**Indexes**
```js
db.annotations.createIndex({ region: 1, date: 1 })
db.annotations.createIndex({ tags: 1 })
```

### Collection: `supplementary_sources`

For additional facts pulled from outside Snowflake (e.g. a policy-stringency
index, vaccination rollout milestones) that are semi-structured and vary in
shape by source:

```json
{
  "_id": ObjectId("..."),
  "region": "India",
  "source_name": "Oxford COVID-19 Government Response Tracker",
  "metric": "stringency_index",
  "value": 82.4,
  "as_of_date": "2021-04-20",
  "metadata": {
    "notes": "National lockdown reinstated in several states",
    "url": "https://..."
  }
}
```

**Why MongoDB here and not Snowflake**

- Annotations are sparse (most dates have zero) — a relational table would
  be mostly NULLs.
- `tags` and `metadata` are variable-shape; different sources attach
  different extra fields.
- Read/write pattern is small, frequent, user-driven writes (comments),
  which suits a document store better than a data warehouse tuned for
  large analytical scans.

The API (`backend/app/mongo_client.py`) exposes this collection through
`GET/POST /annotations`, and the dashboard's "Annotations" tab lets users
add comments directly (Task 5 bonus).
