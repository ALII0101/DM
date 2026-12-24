import pandas as pd
from pathlib import Path

CLEAN_DIR = Path("Olist") / "data_cleaned"

# 1) مراجعة واحدة لكل طلب (الأحدث)
reviews = pd.read_csv(CLEAN_DIR / "order_reviews_clean.csv",
                      parse_dates=["review_answer_timestamp"])
one = (reviews.sort_values("review_answer_timestamp")
              .drop_duplicates("order_id", keep="last"))
print("reviews:", len(reviews), "->", len(one), "| unique orders:", reviews["order_id"].nunique())
one.to_csv(CLEAN_DIR / "order_reviews_one_per_order.csv", index=False, encoding="utf-8")

# 2) إكمال جدول الترجمة (لا يضيف صفاً موجوداً)
trans = pd.read_csv(CLEAN_DIR / "category_translation_clean.csv")
extra = pd.DataFrame({
    "product_category_name": ["pc_gamer", "portateis_cozinha_e_preparadores_de_alimentos", "unknown"],
    "product_category_name_english": ["pc_gamer", "portable_kitchen_and_food_preparers", "unknown"],
})
new_rows = extra[~extra["product_category_name"].isin(trans["product_category_name"])]
trans = pd.concat([trans, new_rows], ignore_index=True)
trans.to_csv(CLEAN_DIR / "category_translation_clean.csv", index=False, encoding="utf-8")
print("translation rows:", len(trans))
