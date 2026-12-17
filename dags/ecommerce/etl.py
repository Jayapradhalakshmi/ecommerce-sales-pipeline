"""ETL logic (pure pandas). Kept separate from the DAG so it is easy to test."""
from __future__ import annotations

import logging
import sqlite3

import pandas as pd

from ecommerce import config

log = logging.getLogger(__name__)


# --------------------------------------------------------------------- EXTRACT
def extract(run_id: str) -> str:
    """Read raw CSVs, check they exist / are non-empty, write them to staging."""
    stage = config.STAGING_DIR / run_id
    stage.mkdir(parents=True, exist_ok=True)

    for name, filename in config.RAW_FILES.items():
        src = config.RAW_DIR / filename
        if not src.exists():
            raise FileNotFoundError(f"Raw file missing: {src}")
        df = pd.read_csv(src)
        if df.empty:
            raise ValueError(f"Raw file is empty: {src}")
        df.to_csv(stage / filename, index=False)
        log.info("Extracted %s: %d rows", name, len(df))

    return str(stage)


# ------------------------------------------------------------------- TRANSFORM
def clean_orders(orders: pd.DataFrame) -> pd.DataFrame:
    df = orders.copy()
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    df["status"] = df["status"].astype("string").str.strip().str.lower()
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["discount_pct"] = pd.to_numeric(df["discount_pct"], errors="coerce").fillna(0)

    before = len(df)
    df = df.drop_duplicates(subset="order_id", keep="first")
    df = df.dropna(subset=["order_id", "customer_id", "product_id", "order_date", "quantity"])
    df = df[df["quantity"] > 0]
    df = df[df["status"].isin(config.VALID_STATUSES)]
    df["discount_pct"] = df["discount_pct"].clip(0, 100)
    log.info("clean_orders: %d -> %d rows", before, len(df))
    return df


def transform(stage_dir: str, run_id: str) -> str:
    """Clean + join the three tables into one fact_sales table."""
    from pathlib import Path

    stage = Path(stage_dir)
    orders = pd.read_csv(stage / config.RAW_FILES["orders"])
    customers = pd.read_csv(stage / config.RAW_FILES["customers"])
    products = pd.read_csv(stage / config.RAW_FILES["products"])

    orders = clean_orders(orders)
    customers = customers.drop_duplicates("customer_id")
    products = products.drop_duplicates("product_id")

    fact = (
        orders.merge(products, on="product_id", how="inner")
        .merge(customers, on="customer_id", how="inner")
    )

    fact["gross_amount"] = fact["quantity"] * fact["unit_price"]
    fact["total_amount"] = (fact["gross_amount"] * (1 - fact["discount_pct"] / 100)).round(2)
    fact["profit"] = (fact["total_amount"] - fact["quantity"] * fact["unit_cost"]).round(2)
    fact["is_revenue"] = fact["status"].isin(config.REVENUE_STATUSES)
    fact["order_date"] = fact["order_date"].dt.date
    fact["order_month"] = pd.to_datetime(fact["order_date"]).dt.to_period("M").astype(str)

    out_dir = config.PROCESSED_DIR / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "fact_sales.csv"
    fact.to_csv(out, index=False)
    log.info("transform: fact_sales has %d rows", len(fact))
    return str(out)


# --------------------------------------------------------------- QUALITY CHECK
def quality_check(fact_path: str) -> str:
    """Fail the pipeline (raise) if the data looks wrong."""
    df = pd.read_csv(fact_path)
    problems = []

    if df.empty:
        problems.append("fact_sales is empty")
    if df["order_id"].duplicated().any():
        problems.append("duplicate order_id found")
    for col in ["order_id", "customer_id", "product_id", "total_amount"]:
        if df[col].isna().any():
            problems.append(f"nulls in {col}")
    if (df["total_amount"] < 0).any():
        problems.append("negative total_amount")
    if (df["quantity"] <= 0).any():
        problems.append("non-positive quantity")

    if problems:
        raise ValueError("Data quality check failed: " + "; ".join(problems))
    log.info("quality_check passed (%d rows)", len(df))
    return fact_path


# ------------------------------------------------------------------------ LOAD
def load(fact_path: str) -> str:
    """Load fact table into the SQLite warehouse (replace = idempotent)."""
    df = pd.read_csv(fact_path)
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(config.WAREHOUSE_DB) as conn:
        df.to_sql("fact_sales", conn, if_exists="replace", index=False)
    log.info("load: %d rows -> %s", len(df), config.WAREHOUSE_DB)
    return str(config.WAREHOUSE_DB)


# --------------------------------------------------------------------- REPORTS
def build_reports(fact_path: str, run_id: str) -> dict:
    """Aggregations business team actually wants."""
    df = pd.read_csv(fact_path)
    rev = df[df["is_revenue"]]

    reports = {
        "daily_revenue": rev.groupby("order_date")
        .agg(orders=("order_id", "nunique"), revenue=("total_amount", "sum"), profit=("profit", "sum"))
        .round(2).reset_index(),
        "monthly_revenue": rev.groupby("order_month")
        .agg(orders=("order_id", "nunique"), revenue=("total_amount", "sum"), profit=("profit", "sum"))
        .round(2).reset_index(),
        "top_products": rev.groupby(["product_id", "product_name", "category"])
        .agg(units_sold=("quantity", "sum"), revenue=("total_amount", "sum"))
        .round(2).reset_index().sort_values("revenue", ascending=False).head(10),
        "category_summary": rev.groupby("category")
        .agg(orders=("order_id", "nunique"), revenue=("total_amount", "sum"), profit=("profit", "sum"))
        .round(2).reset_index().sort_values("revenue", ascending=False),
        "city_summary": rev.groupby("city")
        .agg(orders=("order_id", "nunique"), revenue=("total_amount", "sum"))
        .round(2).reset_index().sort_values("revenue", ascending=False),
        "top_customers": rev.groupby(["customer_id", "customer_name"])
        .agg(orders=("order_id", "nunique"), total_spent=("total_amount", "sum"))
        .round(2).reset_index().sort_values("total_spent", ascending=False).head(10),
    }

    out_dir = config.REPORTS_DIR / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(config.WAREHOUSE_DB) as conn:
        for name, rpt in reports.items():
            rpt.to_csv(out_dir / f"{name}.csv", index=False)
            rpt.to_sql(f"rpt_{name}", conn, if_exists="replace", index=False)

    log.info("build_reports: wrote %d reports to %s", len(reports), out_dir)
    return {"reports_dir": str(out_dir), "total_revenue": float(rev["total_amount"].sum())}
