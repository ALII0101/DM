import sys
from pathlib import Path
import pandas as pd

RAW = Path("Olist") / "data"
CLN = Path("Olist") / "data_cleaned"
BI = Path("Olist") / "powerbi_ready"
REPORT = Path("Olist") / "audit_report.txt"

RAW_FILES = {
    "customers": "olist_customers_dataset.csv", "geo": "olist_geolocation_dataset.csv",
    "items": "olist_order_items_dataset.csv", "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv", "orders": "olist_orders_dataset.csv",
    "products": "olist_products_dataset.csv", "sellers": "olist_sellers_dataset.csv",
    "trans": "product_category_name_translation.csv",
}
CLEAN_FILES = {
    "customers": "customers_clean.csv", "geo": "geolocation_clean.csv",
    "items": "order_items_clean.csv", "payments": "order_payments_clean.csv",
    "reviews": "order_reviews_clean.csv", "orders": "orders_clean.csv",
    "products": "products_clean.csv", "sellers": "sellers_clean.csv",
    "trans": "category_translation_clean.csv",
}
BI_FILES = {
    "customers": "customers_bi.csv", "items": "order_items_bi.csv", "payments": "order_payments_bi.csv",
    "reviews": "reviews_bi.csv", "orders": "orders_bi.csv", "products": "products_bi.csv",
    "sellers": "sellers_bi.csv",
}
UF = {"AC","AL","AP","AM","BA","CE","DF","ES","GO","MA","MT","MS","MG","PA","PB","PR","PE","PI",
      "RJ","RN","RS","RO","RR","SC","SP","SE","TO"}
STATUSES = {"delivered","shipped","canceled","unavailable","invoiced","processing","created","approved"}
PAY_TYPES = {"credit_card","boleto","voucher","debit_card"}

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
_rep = open(REPORT, "w", encoding="utf-8")
class Tee:
    def __init__(self, *s): self.s = s
    def write(self, x):
        for f in self.s: f.write(x)
    def flush(self):
        for f in self.s: f.flush()
sys.stdout = Tee(sys.stdout, _rep)

def load(folder, files):
    return {k: pd.read_csv(folder / f, dtype=str) for k, f in files.items()}
def num(s): return pd.to_numeric(s, errors="coerce")
def dt(s): return pd.to_datetime(s, errors="coerce")
def bad_parse(s, conv): return int((conv(s).isna() & s.notna()).sum())
def n_ws(s):
    s = s.dropna()
    return int((s != s.str.strip()).sum())
def n_upper(s):
    s = s.dropna()
    return int((s != s.str.lower()).sum())
def n_nonascii(s): return int(s.dropna().str.contains(r"[^\x00-\x7F]", regex=True).sum())
def n_weird(s): return int(s.dropna().str.contains(r"[0-9@/\\]", regex=True).sum())
def n_notin(s, valid): return int((~s.isin(valid)).sum())
def n_len_not5(s): return int((s.fillna("").str.len() != 5).sum())

def sec_generic(T, I, F):
    for k, df in T.items():
        F[f"{k}: rows"] = len(df)
        F[f"{k}: null cells"] = int(df.isna().sum().sum())
        I[f"{k}: exact duplicate rows"] = int(df.duplicated().sum())
        I[f"{k}: cells with leading/trailing spaces"] = sum(n_ws(df[c]) for c in df.columns)
    I["trans: duplicate product_category_name"] = int(T["trans"].duplicated(subset=["product_category_name"]).sum())

def sec_customers(T, I, F):
    c = T["customers"]
    I["customers: duplicate customer_id"] = int(c.duplicated(subset=["customer_id"]).sum())
    F["customers: unique people (customer_unique_id)"] = int(c["customer_unique_id"].nunique())
    I["customers: zip not 5 chars"] = n_len_not5(c["customer_zip_code_prefix"])
    I["customers: state not a valid UF"] = n_notin(c["customer_state"], UF)
    I["customers: city has uppercase"] = n_upper(c["customer_city"])
    I["customers: city has non-ASCII"] = n_nonascii(c["customer_city"])
    I["customers: city has digits or @ or /"] = n_weird(c["customer_city"])

def sec_sellers(T, I, F):
    s = T["sellers"]
    I["sellers: duplicate seller_id"] = int(s.duplicated(subset=["seller_id"]).sum())
    I["sellers: zip not 5 chars"] = n_len_not5(s["seller_zip_code_prefix"])
    I["sellers: state not a valid UF"] = n_notin(s["seller_state"], UF)
    I["sellers: city has uppercase"] = n_upper(s["seller_city"])
    I["sellers: city has non-ASCII"] = n_nonascii(s["seller_city"])
    I["sellers: city has digits or @ or /"] = n_weird(s["seller_city"])

def sec_orders(T, I, F):
    o = T["orders"]
    cols = ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
            "order_delivered_customer_date", "order_estimated_delivery_date"]
    I["orders: duplicate order_id"] = int(o.duplicated(subset=["order_id"]).sum())
    I["orders: status not in the 8 known values"] = n_notin(o["order_status"], STATUSES)
    I["orders: unparsable date cells"] = sum(bad_parse(o[c], dt) for c in cols)
    pu, ap, ca, cu, es = (dt(o[c]) for c in cols)
    I["orders: approved before purchase"] = int((ap < pu).sum())
    I["orders: carrier date before approval"] = int((ca < ap).sum())
    I["orders: customer delivery before carrier date"] = int((cu < ca).sum())
    I["orders: customer delivery before purchase"] = int((cu < pu).sum())
    I["orders: estimated date before purchase"] = int((es < pu).sum())
    I["orders: status delivered but no delivery date"] = int(((o["order_status"] == "delivered") & cu.isna()).sum())
    I["orders: delivery date present but status not delivered"] = int(((o["order_status"] != "delivered") & cu.notna()).sum())
    dd = (cu - pu).dt.days
    F["orders: purchase range"] = f"{pu.min()} -> {pu.max()}"
    F["orders: status counts"] = o["order_status"].value_counts().to_dict()
    F["orders: delivery_days min / median / p99 / max"] = f"{dd.min()} / {dd.median()} / {dd.quantile(.99)} / {dd.max()}"
    F["orders: delivery_days > 60"] = int((dd > 60).sum())

def sec_items(T, I, F):
    it = T["items"]
    p, fr = num(it["price"]), num(it["freight_value"])
    I["items: duplicate (order_id, order_item_id)"] = int(it.duplicated(subset=["order_id", "order_item_id"]).sum())
    I["items: price missing/non-numeric"] = int(p.isna().sum())
    I["items: price <= 0"] = int((p <= 0).sum())
    I["items: freight missing/non-numeric"] = int(fr.isna().sum())
    I["items: freight < 0"] = int((fr < 0).sum())
    g = it.assign(n=num(it["order_item_id"])).groupby("order_id")["n"].agg(["max", "count"])
    I["items: orders with gaps in order_item_id"] = int((g["max"] != g["count"]).sum())
    I["items: unparsable shipping_limit_date"] = bad_parse(it["shipping_limit_date"], dt)
    F["items: price sum / freight sum"] = f"{p.sum():,.2f} / {fr.sum():,.2f}"
    F["items: price max / p99"] = f"{p.max():,.2f} / {p.quantile(.99):,.2f}"

def sec_payments(T, I, F):
    pa = T["payments"]
    v, inst = num(pa["payment_value"]), num(pa["payment_installments"])
    I["payments: duplicate (order_id, payment_sequential)"] = int(pa.duplicated(subset=["order_id", "payment_sequential"]).sum())
    I["payments: value missing/non-numeric"] = int(v.isna().sum())
    I["payments: value < 0"] = int((v < 0).sum())
    I["payments: value = 0"] = int((v == 0).sum())
    I["payments: type not in the 4 known types"] = n_notin(pa["payment_type"], PAY_TYPES)
    I["payments: installments < 1"] = int((inst < 1).sum())
    g = pa.assign(n=num(pa["payment_sequential"])).groupby("order_id")["n"].agg(["max", "count"])
    I["payments: orders with gaps in payment_sequential"] = int((g["max"] != g["count"]).sum())
    F["payments: value sum"] = f"{v.sum():,.2f}"
    F["payments: type counts"] = pa["payment_type"].value_counts().to_dict()

def sec_reviews(T, I, F):
    rv = T["reviews"]
    sc = num(rv["review_score"])
    cr, an = dt(rv["review_creation_date"]), dt(rv["review_answer_timestamp"])
    I["reviews: duplicate review_id (extra rows)"] = int(rv.duplicated(subset=["review_id"]).sum())
    I["reviews: duplicate (review_id, order_id)"] = int(rv.duplicated(subset=["review_id", "order_id"]).sum())
    I["reviews: orders with more than one review"] = int((rv.groupby("order_id").size() > 1).sum())
    I["reviews: score missing or outside 1-5"] = int((~sc.isin([1, 2, 3, 4, 5])).sum())
    I["reviews: unparsable date cells"] = bad_parse(rv["review_creation_date"], dt) + bad_parse(rv["review_answer_timestamp"], dt)
    I["reviews: answer before creation"] = int((an < cr).sum())
    F["reviews: score counts"] = sc.value_counts().sort_index().to_dict()
    F["reviews: comment title / message nulls"] = f"{int(rv['review_comment_title'].isna().sum())} / {int(rv['review_comment_message'].isna().sum())}"

def sec_products(T, I, F):
    x = T["products"]
    d = [num(x[c]) for c in ["product_length_cm", "product_height_cm", "product_width_cm"]]
    I["products: duplicate product_id"] = int(x.duplicated(subset=["product_id"]).sum())
    I["products: category missing"] = int(x["product_category_name"].isna().sum())
    I["products: weight = 0"] = int((num(x["product_weight_g"]) == 0).sum())
    I["products: any dimension = 0"] = int(((d[0] == 0) | (d[1] == 0) | (d[2] == 0)).sum())
    I["products: photos qty missing"] = int(x["product_photos_qty"].isna().sum())
    F["products: distinct categories"] = int(x["product_category_name"].nunique())

def sec_geo(T, I, F):
    g = T["geo"]
    la, ln = num(g["geolocation_lat"]), num(g["geolocation_lng"])
    I["geo: lat/lng missing or non-numeric"] = int((la.isna() | ln.isna()).sum())
    I["geo: points outside Brazil box (approx lat -34..6, lng -74..-28)"] = int((~la.between(-34, 6) | ~ln.between(-74, -28)).sum())
    I["geo: zip not 5 chars"] = n_len_not5(g["geolocation_zip_code_prefix"])
    I["geo: state not a valid UF"] = n_notin(g["geolocation_state"], UF)
    I["geo: zip codes mapped to >1 state"] = int((g.groupby("geolocation_zip_code_prefix")["geolocation_state"].nunique() > 1).sum())
    F["geo: unique zip prefixes"] = int(g["geolocation_zip_code_prefix"].nunique())

def sec_cross(T, I, F):
    o, it, pa, rv = T["orders"], T["items"], T["payments"], T["reviews"]
    c, s, pr, ge, tr = T["customers"], T["sellers"], T["products"], T["geo"], T["trans"]
    I["x: orders.customer_id not in customers"] = n_notin(o["customer_id"], set(c["customer_id"]))
    I["x: items.order_id not in orders"] = n_notin(it["order_id"], set(o["order_id"]))
    I["x: items.product_id not in products"] = n_notin(it["product_id"], set(pr["product_id"]))
    I["x: items.seller_id not in sellers"] = n_notin(it["seller_id"], set(s["seller_id"]))
    I["x: payments.order_id not in orders"] = n_notin(pa["order_id"], set(o["order_id"]))
    I["x: reviews.order_id not in orders"] = n_notin(rv["order_id"], set(o["order_id"]))
    I["x: orders without items"] = n_notin(o["order_id"], set(it["order_id"]))
    I["x: orders without payments"] = n_notin(o["order_id"], set(pa["order_id"]))
    I["x: orders without reviews"] = n_notin(o["order_id"], set(rv["order_id"]))
    I["x: customers without orders"] = n_notin(c["customer_id"], set(o["customer_id"]))
    I["x: sellers without items"] = n_notin(s["seller_id"], set(it["seller_id"]))
    I["x: products without items"] = n_notin(pr["product_id"], set(it["product_id"]))
    cats = set(pr["product_category_name"].dropna())
    I["x: product categories missing in translation (distinct)"] = len(cats - set(tr["product_category_name"]))
    zips = set(ge["geolocation_zip_code_prefix"])
    I["x: customers whose zip is not in geolocation"] = n_notin(c["customer_zip_code_prefix"], zips)
    I["x: sellers whose zip is not in geolocation"] = n_notin(s["seller_zip_code_prefix"], zips)
    ps = num(pa["payment_value"]).groupby(pa["order_id"]).sum()
    its = (num(it["price"]) + num(it["freight_value"])).groupby(it["order_id"]).sum()
    both = ps.index.intersection(its.index)
    I["x: orders where payments != items price+freight (tol 0.01)"] = int(((ps.loc[both] - its.loc[both]).abs() > 0.01).sum())

SECTIONS = [("generic", sec_generic), ("customers", sec_customers), ("sellers", sec_sellers),
            ("orders", sec_orders), ("items", sec_items), ("payments", sec_payments),
            ("reviews", sec_reviews), ("products", sec_products), ("geo", sec_geo), ("cross", sec_cross)]

def run(folder, files):
    T = load(folder, files)
    I, F = {}, {}
    for name, fn in SECTIONS:
        try:
            fn(T, I, F)
        except Exception as e:
            F[f"{name}: SECTION SKIPPED"] = repr(e)
    return I, F

def head(t):
    print("\n" + "=" * 78 + "\n" + t + "\n" + "=" * 78)

def show(I, F):
    for k, v in F.items():
        print(f"  {k}: {v}")
    bad = {k: v for k, v in I.items() if v}
    print(f"  -- issues flagged: {len(bad)} of {len(I)} checks --")
    for k, v in bad.items():
        print(f"  [!] {k}: {v}")

def label(a, b):
    if b is None: return "n/a"
    if a == 0 and b == 0: return "ok"
    if b == 0: return "FIXED"
    if b < a: return "reduced"
    if b == a: return "unchanged"
    return "INCREASED"

def audit_bi():
    B = load(BI, BI_FILES)
    I, F = {}, {}
    for k, df in B.items():
        F[f"bi {k}: rows"] = len(df)
    o, it, c, pr, rv, pa, s = (B[k] for k in ["orders", "items", "customers", "products", "reviews", "payments", "sellers"])
    I["bi orders: duplicate order_id"] = int(o.duplicated(subset=["order_id"]).sum())
    I["bi reviews: duplicate order_id"] = int(rv.duplicated(subset=["order_id"]).sum())
    I["bi products: duplicate product_id"] = int(pr.duplicated(subset=["product_id"]).sum())
    I["bi customers: duplicate customer_id"] = int(c.duplicated(subset=["customer_id"]).sum())
    I["bi sellers: duplicate seller_id"] = int(s.duplicated(subset=["seller_id"]).sum())
    I["bi items: order_id not in orders"] = n_notin(it["order_id"], set(o["order_id"]))
    I["bi items: product_id not in products"] = n_notin(it["product_id"], set(pr["product_id"]))
    I["bi items: seller_id not in sellers"] = n_notin(it["seller_id"], set(s["seller_id"]))
    I["bi orders: customer_id not in customers"] = n_notin(o["customer_id"], set(c["customer_id"]))
    I["bi reviews: order_id not in orders"] = n_notin(rv["order_id"], set(o["order_id"]))
    I["bi payments: order_id not in orders"] = n_notin(pa["order_id"], set(o["order_id"]))
    I["bi products: category_english missing"] = int(pr["category_english"].isna().sum())
    F["bi products: 'Unknown' category products"] = int((pr["category_english"] == "Unknown").sum())
    F["bi products: distinct categories"] = int(pr["category_english"].nunique())
    I["bi customers: state_name missing"] = int(c["state_name"].isna().sum())
    dd, il = num(o["delivery_days"]), num(o["is_late"])
    I["bi orders: delivery_days < 0"] = int((dd < 0).sum())
    I["bi orders: is_late present but delivery_days missing"] = int((il.notna() & dd.isna()).sum())
    F["bi orders: delivery_days median / p99 / max"] = f"{dd.median()} / {dd.quantile(.99)} / {dd.max()}"
    F["bi orders: delivery_days > 60"] = int((dd > 60).sum())
    F["bi orders: is_late measured / late / late %"] = f"{int(il.notna().sum())} / {int(il.sum())} / {100 * il.sum() / il.notna().sum():.2f}%"
    F["bi orders: delivery_status counts"] = o["delivery_status"].value_counts(dropna=False).to_dict()
    pu = dt(o["order_purchase_timestamp"])
    F["bi orders: purchase range"] = f"{pu.min()} -> {pu.max()}"
    F["bi orders: outside 2017-01..2018-08"] = int(((pu < "2017-01-01") | (pu >= "2018-09-01")).sum())
    I["bi payments: payment_type = not_defined rows"] = int((pa["payment_type"] == "not_defined").sum())
    I["bi payments: value = 0 rows"] = int((num(pa["payment_value"]) == 0).sum())
    return I, F

head("PART 1: RAW DATA (Olist\\data) - what the data really contains")
Ir, Fr = run(RAW, RAW_FILES)
show(Ir, Fr)

head("PART 2: CLEANED (Olist\\data_cleaned) vs RAW")
Ic, Fc = run(CLN, CLEAN_FILES)
for k in Fr:
    if k.endswith(": rows") or k.endswith(": null cells"):
        print(f"  {k}: raw={Fr[k]} | cleaned={Fc.get(k)}")
rows = []
for k, a in Ir.items():
    b = Ic.get(k)
    if a == 0 and (b == 0 or b is None):
        continue
    rows.append((k, a, b, label(a, b)))
print()
print(pd.DataFrame(rows, columns=["check", "raw", "cleaned", "status"]).to_string(index=False))
left = [k for k, v in Ic.items() if v]
print(f"\n  STILL > 0 AFTER CLEANING: {len(left)} checks")
for k in left:
    print(f"   - {k}: {Ic[k]}")

head("PART 3: POWER BI READY FILES (Olist\\powerbi_ready)")
Ib, Fb = audit_bi()
show(Ib, Fb)

print("\nReport saved to:", REPORT.resolve())
_rep.close()
