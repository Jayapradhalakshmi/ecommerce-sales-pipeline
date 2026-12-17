"""Central config: all paths live here so DAG and ETL code stay clean."""
import os
from pathlib import Path

# Project root = two levels above this file (dags/ecommerce/config.py)
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Override with env var ECOM_DATA_DIR if you want data somewhere else
DATA_DIR = Path(os.getenv("ECOM_DATA_DIR", PROJECT_ROOT / "data"))

RAW_DIR = DATA_DIR / "raw"
STAGING_DIR = DATA_DIR / "staging"
PROCESSED_DIR = DATA_DIR / "processed"
REPORTS_DIR = DATA_DIR / "reports"
WAREHOUSE_DB = DATA_DIR / "warehouse.db"   # SQLite acts as our mini data warehouse

RAW_FILES = {
    "orders": "orders.csv",
    "customers": "customers.csv",
    "products": "products.csv",
}

# Orders in these statuses count as real revenue
REVENUE_STATUSES = {"completed", "shipped", "delivered"}
VALID_STATUSES = REVENUE_STATUSES | {"pending", "cancelled", "returned"}
