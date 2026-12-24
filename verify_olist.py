from pathlib import Path
import pandas as pd

RAW_DIR = Path("Olist/data")
CLEAN_DIR = Path("Olist/data_cleaned")

PAIRS = [
    ("olist_customers_dataset.csv", "customers_clean.csv"),
    ("olist_sellers_dataset.csv", "sellers_clean.csv"),
    ("olist_orders_dataset.csv", "orders_clean.csv"),
    ("olist_order_items_dataset.csv", "order_items_clean.csv"),
    ("olist_order_payments_dataset.csv", "order_payments_clean.csv"),
    ("olist_order_reviews_dataset.csv", "order_reviews_clean.csv"),
    ("olist_products_dataset.csv", "products_clean.csv"),
    ("product_category_name_translation.csv", "category_translation_clean.csv"),
    ("olist_geolocation_dataset.csv", "geolocation_clean.csv"),
]

rows = []
for raw_name, clean_name in PAIRS:
    raw_df = pd.read_csv(RAW_DIR / raw_name)
    clean_df = pd.read_csv(CLEAN_DIR / clean_name)

    rows.append({
        "file": clean_name,
        "raw_rows": len(raw_df),
        "clean_rows": len(clean_df),
        "row_diff": len(clean_df) - len(raw_df),
        "raw_cols": raw_df.shape[1],
        "clean_cols": clean_df.shape[1],
        "raw_nulls": int(raw_df.isna().sum().sum()),
        "clean_nulls": int(clean_df.isna().sum().sum()),
        "clean_dups": int(clean_df.duplicated().sum()),
    })

report = pd.DataFrame(rows)
print(report.to_string(index=False))

# فحص سريع لسلامة المفاتيح الأساسية في الجداول النظيفة
orders = pd.read_csv(CLEAN_DIR / "orders_clean.csv")
customers = pd.read_csv(CLEAN_DIR / "customers_clean.csv")
items = pd.read_csv(CLEAN_DIR / "order_items_clean.csv")
products = pd.read_csv(CLEAN_DIR / "products_clean.csv")
sellers = pd.read_csv(CLEAN_DIR / "sellers_clean.csv")

print("\n--- FK Checks ---")
print("orders missing customer_id:", (~orders["customer_id"].isin(customers["customer_id"])).sum())
print("items missing order_id:", (~items["order_id"].isin(orders["order_id"])).sum())
print("items missing product_id:", (~items["product_id"].isin(products["product_id"])).sum())
print("items missing seller_id:", (~items["seller_id"].isin(sellers["seller_id"])).sum())
payments = pd.read_csv(CLEAN_DIR / "order_payments_clean.csv")
reviews  = pd.read_csv(CLEAN_DIR / "order_reviews_clean.csv")
trans    = pd.read_csv(CLEAN_DIR / "category_translation_clean.csv")

print("\n--- EXTRA CHECKS ---")
print("payments missing order_id:", (~payments["order_id"].isin(orders["order_id"])).sum())
print("reviews missing order_id:", (~reviews["order_id"].isin(orders["order_id"])).sum())
print("orders without items:", (~orders["order_id"].isin(items["order_id"])).sum())
print("orders without payments:", (~orders["order_id"].isin(payments["order_id"])).sum())
print("orders with >1 review:", (reviews.groupby("order_id").size() > 1).sum())
print("reviews nulls by column:\n", reviews.isna().sum()[lambda s: s > 0])
print(orders["order_status"].value_counts())

d = pd.to_datetime(orders["order_purchase_timestamp"])
print("range:", d.min(), "->", d.max())
print(d.dt.to_period("M").value_counts().sort_index())

print("untranslated:", sorted(set(products["product_category_name"].dropna()) - set(trans["product_category_name"])))
