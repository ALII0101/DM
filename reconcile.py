import pandas as pd
from pathlib import Path

C = Path("Olist") / "data_cleaned"
o = pd.read_csv(C / "orders_clean.csv", parse_dates=["order_purchase_timestamp"])
i = pd.read_csv(C / "order_items_clean.csv")

m = i.merge(o[["order_id", "order_status", "order_purchase_timestamp"]], on="order_id")
m = m[
    ~m["order_status"].isin(["canceled", "unavailable"])
    & (m["order_purchase_timestamp"] >= "2017-01-01")
    & (m["order_purchase_timestamp"] < "2018-09-01")
]

sales, orders_n = m["price"].sum(), m["order_id"].nunique()
print("Sales:", round(sales, 2), "| Orders:", orders_n, "| AOV:", round(sales / orders_n, 2))

b = pd.read_csv(C.parent / "powerbi_ready" / "orders_bi.csv", parse_dates=["order_purchase_timestamp"])
b = b[(b["order_purchase_timestamp"] >= "2017-01-01") & (b["order_purchase_timestamp"] < "2018-09-01")]
print(
    "On-time %:",
    round(100 * (1 - b["is_late"].sum() / b["is_late"].count()), 2),
    "| Avg delivery days:",
    round(b.loc[b["order_status"] == "delivered", "delivery_days"].mean(), 2),
)
