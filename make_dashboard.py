"""Build docs/data/olist.json for the dashboard on the home page.

Needs build/07/order_summary.csv (written by notebook 07) and the raw Olist orders file.
Totals are checked against the figures in notebooks 05 and 07 before anything is written.
"""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent
RAW = ROOT.parent / "DataAnalyticsProjrectIdeas/07_Ecommerce_Business_SQL/data/olist_orders_dataset.csv"
M5, M7 = (json.loads((ROOT / f"build/{n}/metrics.json").read_text()) for n in ("05", "07"))

d = pd.read_csv(ROOT / "build/07/order_summary.csv", parse_dates=["month"])
o = pd.read_csv(RAW, parse_dates=["order_delivered_customer_date", "order_estimated_delivery_date"])
late = o.order_delivered_customer_date.dt.normalize() > o.order_estimated_delivery_date.dt.normalize()
d = d.merge(pd.DataFrame({"order_id": o.order_id, "late": late, "got": o.order_delivered_customer_date.notna()}), on="order_id", validate="1:1")
assert len(d) == 99441
d = d[d.month.between("2017-01-01", "2018-08-01")].copy()
d["first"] = d.revenue.where(d.order_no == 1, 0).fillna(0)
d["again"] = d.revenue.where(d.order_no > 1, 0).fillna(0)
rated = (d.status == "delivered") & d.got & d.review.notna()
low = d.review <= 2
for name, mask in {"lateN": rated & d.late, "lateLow": rated & d.late & low, "okN": rated & ~d.late, "okLow": rated & ~d.late & low}.items():
    d[name] = mask.astype(int)
d["orders"] = 1
d["priced"] = d.revenue.notna().astype(int)

cols = ["first", "again", "orders", "priced", "lateN", "lateLow", "okN", "okLow"]
t = d[cols].sum()
assert abs(t["again"] / (t["first"] + t["again"]) * 100 - M7["ret_share"]) < .01
assert abs(t.lateLow / t.lateN * 100 - M5["low_late"]) < .5 and abs(t.okLow / t.okN * 100 - M5["low_ok"]) < .5
g = d.groupby(["month", "state"])[cols].sum().round().astype(int).reset_index()
months = sorted(g.month.unique())
states = d.groupby("state").revenue.sum().sort_values(ascending=False).index.tolist()
rows = [[months.index(r.month), states.index(r.state), *[int(r._asdict()[c]) for c in cols]] for r in g.itertuples()]
out = ROOT / "docs/data/olist.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps({"months": [pd.Timestamp(m).strftime("%Y-%m") for m in months], "states": states, "cols": cols, "rows": rows}, separators=(",", ":")))
print(out.stat().st_size, "bytes", len(rows), "rows", t.to_dict(), round(t.lateLow / t.lateN * 100, 1), round(t.okLow / t.okN * 100, 1))
