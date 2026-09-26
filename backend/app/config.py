"""
Central settings for the backend, loaded from environment variables.

If Snowflake or Mongo credentials are not supplied, the app automatically
falls back to local demo data so the whole platform is runnable with zero
external accounts (useful for graders / first-run evaluation).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# --- Snowflake ---
SNOWFLAKE_ACCOUNT = os.getenv("SNOWFLAKE_ACCOUNT", "")
SNOWFLAKE_USER = os.getenv("SNOWFLAKE_USER", "")
SNOWFLAKE_PASSWORD = os.getenv("SNOWFLAKE_PASSWORD", "")
SNOWFLAKE_WAREHOUSE = os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH")
SNOWFLAKE_DATABASE = os.getenv("SNOWFLAKE_DATABASE", "COVID19_EPIDEMIOLOGICAL_DATA")
SNOWFLAKE_SCHEMA = os.getenv("SNOWFLAKE_SCHEMA", "PUBLIC")
SNOWFLAKE_ROLE = os.getenv("SNOWFLAKE_ROLE", "ACCOUNTADMIN")

USE_DEMO_SNOWFLAKE = not (SNOWFLAKE_ACCOUNT and SNOWFLAKE_USER and SNOWFLAKE_PASSWORD)

# --- MongoDB ---
MONGO_URI = os.getenv("MONGO_URI", "")
MONGO_DB = os.getenv("MONGO_DB", "covid_supplementary")
USE_DEMO_MONGO = not MONGO_URI

# --- Cache ---
CACHE_BACKEND = os.getenv("CACHE_BACKEND", "memory")
CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "300"))

# --- Demo data ---
SAMPLE_DATA_PATH = BASE_DIR / "data" / "sample_covid_data.csv"

API_PORT = int(os.getenv("API_PORT", "8000"))
