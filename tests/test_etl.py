import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dags"))
from ecommerce import etl  # noqa: E402


def make_orders():
    return pd.DataFrame({
        "order_id": [1, 1, 2, 3, 4],
        "customer_id": [1, 1, 2, None, 3],
        "product_id": [1, 1, 1, 1, 1],
        "order_date": ["2024-01-01"] * 5,
        "quantity": [2, 2, -1, 1, 3],
        "discount_pct": [10, 10, 0, 0, None],
        "status": [" Completed ", "completed", "completed", "completed", "SHIPPED"],
    })


def test_clean_orders_removes_bad_rows():
    out = etl.clean_orders(make_orders())
    assert out["order_id"].tolist() == [1, 4]       # dup, negative qty, null customer removed
    assert set(out["status"]) == {"completed", "shipped"}
    assert out["discount_pct"].isna().sum() == 0


def test_quality_check_fails_on_negative(tmp_path):
    p = tmp_path / "f.csv"
    pd.DataFrame({"order_id": [1], "customer_id": [1], "product_id": [1],
                  "total_amount": [-5.0], "quantity": [1]}).to_csv(p, index=False)
    with pytest.raises(ValueError):
        etl.quality_check(str(p))
