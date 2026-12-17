"""Run the whole pipeline WITHOUT Airflow (quick sanity check)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dags"))
from ecommerce import etl

run_id = "local_run"
stage = etl.extract(run_id)
fact = etl.transform(stage, run_id)
etl.quality_check(fact)
etl.load(fact)
print(etl.build_reports(fact, run_id))
