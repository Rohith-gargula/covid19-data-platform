-- Task 2: Data exploration of the COVID-19 Marketplace dataset.
-- Adjust table/column names to match the exact share schema once connected
-- (Marketplace shares occasionally rename columns between versions).

-- 1. Structure & row counts
SELECT COUNT(*) AS total_rows, COUNT(DISTINCT region) AS distinct_regions,
       MIN(date) AS earliest_date, MAX(date) AS latest_date
FROM COVID_DATA;

-- 2. Data quality gaps: regions with missing days in their time series
WITH date_bounds AS (
  SELECT region, MIN(date) AS start_date, MAX(date) AS end_date
  FROM COVID_DATA
  GROUP BY region
),
expected_days AS (
  SELECT region, DATEDIFF('day', start_date, end_date) + 1 AS expected_count
  FROM date_bounds
),
actual_days AS (
  SELECT region, COUNT(*) AS actual_count
  FROM COVID_DATA
  GROUP BY region
)
SELECT e.region, e.expected_count, a.actual_count,
       e.expected_count - a.actual_count AS missing_days
FROM expected_days e
JOIN actual_days a USING (region)
WHERE e.expected_count != a.actual_count
ORDER BY missing_days DESC;

-- 3. Enrichment join: bring in population/demographic data staged from
--    Kaggle (loaded into a separate table via Python, see backend enrichment
--    scripts) to compute per-capita metrics.
SELECT c.region, c.date, c.new_cases,
       ROUND(c.new_cases / d.population * 1e6, 2) AS new_cases_per_million
FROM COVID_DATA c
JOIN DEMOGRAPHICS d ON c.region = d.region
ORDER BY c.date DESC
LIMIT 100;

-- 4. Automating EDA: a lightweight "profiling" query pattern that can be
--    parameterized per column and scheduled as a Snowflake task, so new
--    data loads get an automatic freshness/quality report.
SELECT region,
       COUNT(*) AS n,
       AVG(new_cases) AS avg_new_cases,
       STDDEV(new_cases) AS stddev_new_cases,
       APPROX_PERCENTILE(new_cases, 0.5) AS median_new_cases,
       SUM(IFF(new_cases < 0, 1, 0)) AS negative_value_flags
FROM COVID_DATA
GROUP BY region;
