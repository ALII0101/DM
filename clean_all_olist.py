from pathlib import Path
import pandas as pd

DATA_DIR = Path("Olist/data")
OUT_DIR = Path("Olist/data_cleaned")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def strip_and_lower(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip().str.lower()


def clean_customers() -> None:
    df = pd.read_csv(DATA_DIR / "olist_customers_dataset.csv").drop_duplicates()
    df["customer_zip_code_prefix"] = df["customer_zip_code_prefix"].astype("string").str.strip().str.zfill(5)
    df["customer_city"] = strip_and_lower(df["customer_city"])
    df["customer_state"] = df["customer_state"].astype("string").str.strip().str.upper()
    df.to_csv(OUT_DIR / "customers_clean.csv", index=False)


def clean_sellers() -> None:
    df = pd.read_csv(DATA_DIR / "olist_sellers_dataset.csv").drop_duplicates()
    df["seller_zip_code_prefix"] = df["seller_zip_code_prefix"].astype("string").str.strip().str.zfill(5)
    df["seller_city"] = strip_and_lower(df["seller_city"])
    df["seller_state"] = df["seller_state"].astype("string").str.strip().str.upper()
    df.to_csv(OUT_DIR / "sellers_clean.csv", index=False)


def clean_orders() -> None:
    df = pd.read_csv(DATA_DIR / "olist_orders_dataset.csv").drop_duplicates()
    date_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    for col in date_cols:
        df[col] = pd.to_datetime(df[col], errors="coerce")
    df["order_status"] = strip_and_lower(df["order_status"])
    df.to_csv(OUT_DIR / "orders_clean.csv", index=False)


def clean_order_items() -> None:
    df = pd.read_csv(DATA_DIR / "olist_order_items_dataset.csv").drop_duplicates()
    df["shipping_limit_date"] = pd.to_datetime(df["shipping_limit_date"], errors="coerce")
    df["price"] = pd.to_numeric(df["price"], errors="coerce").round(2)
    df["freight_value"] = pd.to_numeric(df["freight_value"], errors="coerce").round(2)
    df.to_csv(OUT_DIR / "order_items_clean.csv", index=False)


def clean_order_payments() -> None:
    df = pd.read_csv(DATA_DIR / "olist_order_payments_dataset.csv").drop_duplicates()
    df["payment_value"] = pd.to_numeric(df["payment_value"], errors="coerce").round(2)
    df["payment_type"] = strip_and_lower(df["payment_type"])
    df.to_csv(OUT_DIR / "order_payments_clean.csv", index=False)


def clean_order_reviews() -> None:
    df = pd.read_csv(DATA_DIR / "olist_order_reviews_dataset.csv").drop_duplicates()
    for col in ["review_creation_date", "review_answer_timestamp"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")
    for col in ["review_comment_title", "review_comment_message"]:
        df[col] = df[col].astype("string").str.strip().fillna("No comment")
    df.to_csv(OUT_DIR / "order_reviews_clean.csv", index=False)


def clean_products_and_translation() -> None:
    trans = pd.read_csv(DATA_DIR / "product_category_name_translation.csv").drop_duplicates()
    trans["product_category_name"] = strip_and_lower(trans["product_category_name"])
    trans["product_category_name_english"] = strip_and_lower(trans["product_category_name_english"])
    trans.to_csv(OUT_DIR / "category_translation_clean.csv", index=False)

    products = pd.read_csv(DATA_DIR / "olist_products_dataset.csv").drop_duplicates()
    products["product_category_name"] = (
        products["product_category_name"].astype("string").str.strip().str.lower().fillna("unknown")
    )
    products.to_csv(OUT_DIR / "products_clean.csv", index=False)



def clean_geolocation() -> None:
    df = pd.read_csv(DATA_DIR / "olist_geolocation_dataset.csv").drop_duplicates()
    df["geolocation_zip_code_prefix"] = (
        df["geolocation_zip_code_prefix"].astype("string").str.strip().str.zfill(5)
    )
    df["geolocation_city"] = strip_and_lower(df["geolocation_city"])
    df["geolocation_state"] = df["geolocation_state"].astype("string").str.strip().str.upper()

    geo = (
        df.groupby("geolocation_zip_code_prefix", as_index=False)
        .agg(
            geolocation_lat=("geolocation_lat", "mean"),
            geolocation_lng=("geolocation_lng", "mean"),
            geolocation_city=("geolocation_city", "first"),
            geolocation_state=("geolocation_state", "first"),
        )
    )
    geo.to_csv(OUT_DIR / "geolocation_clean.csv", index=False)

def main() -> None:
    clean_geolocation()
    clean_customers()
    clean_sellers()
    clean_orders()
    clean_order_items()
    clean_order_payments()
    clean_order_reviews()
    clean_products_and_translation()
    print(f"Done. Cleaned files saved to: {OUT_DIR.resolve()}")


if __name__ == "__main__":
    main()

