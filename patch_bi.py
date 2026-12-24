import pandas as pd
from pathlib import Path

B = Path("Olist") / "powerbi_ready"

# 1) is_late at day level + readable delivery status
o = pd.read_csv(
    B / "orders_bi.csv",
    parse_dates=["order_delivered_customer_date", "order_estimated_delivery_date"],
)
ok = o["order_delivered_customer_date"].notna() & o["order_estimated_delivery_date"].notna()
late_ts = int(o["is_late"].sum())
o["is_late"] = pd.NA
o.loc[ok, "is_late"] = (
    o.loc[ok, "order_delivered_customer_date"].dt.normalize()
    > o.loc[ok, "order_estimated_delivery_date"].dt.normalize()
).astype(int)
o["is_late"] = o["is_late"].astype("Int64")
o["delivery_status"] = o["is_late"].map({0: "On time", 1: "Late"})
print("late (timestamp):", late_ts, "| late (day level):", int(o["is_late"].sum()), "| measured:", int(ok.sum()))
o.to_csv(B / "orders_bi.csv", index=False, encoding="utf-8")

# 2) full state names (ASCII only) + drop unused zip columns
STATES = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapa", "AM": "Amazonas", "BA": "Bahia",
    "CE": "Ceara", "DF": "Distrito Federal", "ES": "Espirito Santo", "GO": "Goias",
    "MA": "Maranhao", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul", "MG": "Minas Gerais",
    "PA": "Para", "PB": "Paraiba", "PR": "Parana", "PE": "Pernambuco", "PI": "Piaui",
    "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte", "RS": "Rio Grande do Sul",
    "RO": "Rondonia", "RR": "Roraima", "SC": "Santa Catarina", "SP": "Sao Paulo",
    "SE": "Sergipe", "TO": "Tocantins",
}
c = pd.read_csv(B / "customers_bi.csv")
c["state_name"] = c["customer_state"].map(STATES)
print("unmapped states:", int(c["state_name"].isna().sum()))
c.drop(columns=["customer_zip_code_prefix"], errors="ignore").to_csv(B / "customers_bi.csv", index=False, encoding="utf-8")

s = pd.read_csv(B / "sellers_bi.csv").drop(columns=["seller_zip_code_prefix"], errors="ignore")
s.to_csv(B / "sellers_bi.csv", index=False, encoding="utf-8")
print("patched OK")
