from pathlib import Path
import pandas as pd

C = Path("Olist") / "data_cleaned"
OUT = Path("Olist") / "powerbi_ready"
OUT.mkdir(parents=True, exist_ok=True)

# 1) Orders: purchase_date, delivery_days, is_late
orders = pd.read_csv(
    C / "orders_clean.csv",
    parse_dates=[
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
)
orders["purchase_date"] = orders["order_purchase_timestamp"].dt.date
orders["delivery_days"] = (
    orders["order_delivered_customer_date"] - orders["order_purchase_timestamp"]
).dt.days
orders["is_late"] = pd.NA
has_deliv = orders["order_delivered_customer_date"].notna() & orders["order_estimated_delivery_date"].notna()
orders.loc[has_deliv, "is_late"] = (
    orders.loc[has_deliv, "order_delivered_customer_date"]
    > orders.loc[has_deliv, "order_estimated_delivery_date"]
).astype(int)
orders.to_csv(OUT / "orders_bi.csv", index=False, encoding="utf-8")

# 2) Order Items
items = pd.read_csv(C / "order_items_clean.csv")
items["price"] = pd.to_numeric(items["price"], errors="coerce").round(2)
items["freight_value"] = pd.to_numeric(items["freight_value"], errors="coerce").round(2)
items = items.drop(columns=["shipping_limit_date"], errors="ignore")
items.to_csv(OUT / "order_items_bi.csv", index=False, encoding="utf-8")

# 3) Products merged with English translation & cleaned names
products = pd.read_csv(C / "products_clean.csv")
trans = pd.read_csv(C / "category_translation_clean.csv")
products = products.merge(trans, on="product_category_name", how="left")
products["category_english"] = (
    products["product_category_name_english"]
    .fillna("unknown")
    .astype("string")
    .str.replace("_", " ", regex=False)
    .str.strip()
    .str.title()
)
products = products[["product_id", "product_category_name", "category_english"]]
products.to_csv(OUT / "products_bi.csv", index=False, encoding="utf-8")

# 4) Reviews: one per order & drop heavy text columns
reviews = pd.read_csv(C / "order_reviews_one_per_order.csv")
reviews = reviews.drop(columns=["review_comment_title", "review_comment_message"], errors="ignore")
reviews.to_csv(OUT / "reviews_bi.csv", index=False, encoding="utf-8")

# 5) Customers: add country = "Brazil"
customers = pd.read_csv(C / "customers_clean.csv")
customers["customer_zip_code_prefix"] = customers["customer_zip_code_prefix"].astype("string").str.zfill(5)
customers["country"] = "Brazil"
customers.to_csv(OUT / "customers_bi.csv", index=False, encoding="utf-8")

# 6) Payments & Sellers
payments = pd.read_csv(C / "order_payments_clean.csv")
payments["payment_value"] = pd.to_numeric(payments["payment_value"], errors="coerce").round(2)
payments.to_csv(OUT / "order_payments_bi.csv", index=False, encoding="utf-8")

sellers = pd.read_csv(C / "sellers_clean.csv")
sellers["seller_zip_code_prefix"] = sellers["seller_zip_code_prefix"].astype("string").str.zfill(5)
sellers.to_csv(OUT / "sellers_bi.csv", index=False, encoding="utf-8")

print("DONE! Ready for Power BI in:", OUT.resolve())
