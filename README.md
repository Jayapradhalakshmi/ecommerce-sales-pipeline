# E-commerce Sales Data Pipeline (Airflow + pandas)

```
raw CSVs ──► extract ──► transform ──► quality_check ──► load ──► build_reports
(orders, customers, products)   (clean+join)   (fail on bad data)  (SQLite)  (CSV + SQL tables)
```

## Structure
```
dags/ecommerce_sales_dag.py   # Airflow DAG (TaskFlow API)
dags/ecommerce/config.py      # paths & constants
dags/ecommerce/etl.py         # all pandas logic
scripts/generate_sample_data.py   # makes dirty sample data
scripts/run_local.py          # run pipeline without Airflow
tests/test_etl.py             # pytest unit tests
```

## Setup
```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt \
  --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.9.3/constraints-3.11.txt"

python scripts/generate_sample_data.py      # creates data/raw/*.csv
python scripts/run_local.py                 # test ETL without Airflow
pytest -q                                   # unit tests
```

## Run with Airflow
```bash
export AIRFLOW_HOME=$(pwd)/airflow_home
export AIRFLOW__CORE__DAGS_FOLDER=$(pwd)/dags
export AIRFLOW__CORE__LOAD_EXAMPLES=False
airflow standalone          # prints admin password in the terminal
```
Open http://localhost:8080 → enable `ecommerce_sales_pipeline` → Trigger.

## Outputs
- `data/warehouse.db` (SQLite): `fact_sales`, `rpt_daily_revenue`, `rpt_monthly_revenue`, `rpt_top_products`, `rpt_category_summary`, `rpt_city_summary`, `rpt_top_customers`
- `data/reports/<date>/*.csv`

## Ideas to extend
- Swap SQLite for PostgreSQL (`PostgresHook`)
- Add `FileSensor` to wait for new raw files
- Email/Slack alert on failure (`on_failure_callback`)
- Incremental load by `order_date` instead of full replace
- Streamlit / Power BI dashboard on top of `warehouse.db`
