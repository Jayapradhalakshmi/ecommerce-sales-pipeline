"""
E-commerce Sales Pipeline
extract -> transform -> quality_check -> load -> build_reports
"""
from __future__ import annotations

from datetime import timedelta

import pendulum
from airflow.decorators import dag, task

from ecommerce import etl

default_args = {
    "owner": "data-team",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}


@dag(
    dag_id="ecommerce_sales_pipeline",
    description="Daily e-commerce sales ETL using pandas",
    schedule="@daily",
    start_date=pendulum.datetime(2024, 1, 1, tz="UTC"),
    catchup=False,
    default_args=default_args,
    tags=["ecommerce", "etl", "pandas"],
)
def ecommerce_sales_pipeline():
    @task
    def extract(ds=None) -> str:
        return etl.extract(run_id=ds)

    @task
    def transform(stage_dir: str, ds=None) -> str:
        return etl.transform(stage_dir, run_id=ds)

    @task
    def quality_check(fact_path: str) -> str:
        return etl.quality_check(fact_path)

    @task
    def load(fact_path: str) -> str:
        return etl.load(fact_path)

    @task
    def build_reports(fact_path: str, _loaded: str, ds=None) -> dict:
        # _loaded is only here so reports run AFTER the warehouse load
        return etl.build_reports(fact_path, run_id=ds)

    stage = extract()
    fact = transform(stage)
    checked = quality_check(fact)
    loaded = load(checked)
    build_reports(checked, loaded)


ecommerce_sales_pipeline()
