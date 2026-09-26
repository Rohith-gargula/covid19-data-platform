-- Task 9: Pattern recognition using Snowflake's MATCH_RECOGNIZE.
-- Detects "surge" episodes: 3+ consecutive days where new_cases grew
-- more than 20% day-over-day, for a given region.
--
-- Bound by the API as a parameterized query (region = %(region)s);
-- see backend/app/snowflake_client.py -> detect_surges().

SELECT *
FROM COVID_DATA
MATCH_RECOGNIZE (
  PARTITION BY region
  ORDER BY date
  MEASURES
    FIRST(UP.date) AS surge_start_date,
    LAST(UP.date)  AS surge_end_date,
    COUNT(UP.date) AS surge_length_days,
    MAX(UP.new_cases) AS peak_new_cases
  ONE ROW PER MATCH
  AFTER MATCH SKIP PAST LAST ROW
  PATTERN (UP{3,})
  DEFINE
    -- PREV() is MATCH_RECOGNIZE's native way to reference the prior row
    -- within the pattern match (LAG/OVER can't be used inside DEFINE).
    UP AS new_cases > 1.2 * PREV(new_cases)
)
WHERE region = %(region)s
ORDER BY surge_start_date;
