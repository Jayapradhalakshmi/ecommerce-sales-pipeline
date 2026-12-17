"""Creates realistic (slightly dirty) sample data in data/raw/."""
import numpy as np
import pandas as pd
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(42)

cities = ["Chennai", "Salem", "Coimbatore", "Madurai", "Bengaluru", "Hyderabad", "Mumbai", "Delhi"]
customers = pd.DataFrame({
    "customer_id": range(1, 201),
    "customer_name": [f"Customer {i}" for i in range(1, 201)],
    "city": rng.choice(cities, 200),
    "signup_date": pd.to_datetime("2023-01-01") + pd.to_timedelta(rng.integers(0, 365, 200), unit="D"),
})

catalog = {
    "Electronics": [("Wireless Earbuds", 1999, 1100), ("Smart Watch", 3499, 2200), ("Power Bank", 1299, 700), ("Bluetooth Speaker", 2499, 1400)],
    "Fashion": [("Cotton T-Shirt", 499, 200), ("Jeans", 1299, 600), ("Sneakers", 2199, 1100), ("Backpack", 999, 450)],
    "Home": [("Mixer Grinder", 2999, 1800), ("Bedsheet Set", 1199, 500), ("LED Lamp", 599, 250), ("Water Bottle", 399, 150)],
    "Books": [("Python Handbook", 699, 300), ("Data Science Guide", 899, 400), ("Tamil Classics", 349, 150)],
}
rows, pid = [], 1
for cat, items in catalog.items():
    for name, price, cost in items:
        rows.append((pid, name, cat, price, cost))
        pid += 1
products = pd.DataFrame(rows, columns=["product_id", "product_name", "category", "unit_price", "unit_cost"])

n = 3000
orders = pd.DataFrame({
    "order_id": range(10001, 10001 + n),
    "customer_id": rng.integers(1, 201, n),
    "product_id": rng.integers(1, len(products) + 1, n),
    "order_date": (pd.to_datetime("2024-01-01") + pd.to_timedelta(rng.integers(0, 180, n), unit="D")).strftime("%Y-%m-%d"),
    "quantity": rng.integers(1, 5, n),
    "discount_pct": rng.choice([0, 0, 5, 10, 15, 20], n),
    "status": rng.choice(["completed", "shipped", "delivered", "pending", "cancelled", "returned"], n,
                         p=[0.4, 0.2, 0.2, 0.08, 0.08, 0.04]),
})

# --- inject dirty data so the cleaning step has real work ---
orders = pd.concat([orders, orders.sample(40, random_state=1)])            # duplicates
orders.loc[orders.sample(25, random_state=2).index, "customer_id"] = np.nan  # null customer
orders.loc[orders.sample(20, random_state=3).index, "quantity"] = -1         # bad quantity
orders.loc[orders.sample(60, random_state=4).index, "status"] = "  Completed "  # messy text
orders = orders.sample(frac=1, random_state=5).reset_index(drop=True)

customers.to_csv(RAW / "customers.csv", index=False)
products.to_csv(RAW / "products.csv", index=False)
orders.to_csv(RAW / "orders.csv", index=False)
print(f"Generated: {len(customers)} customers, {len(products)} products, {len(orders)} orders -> {RAW}")
