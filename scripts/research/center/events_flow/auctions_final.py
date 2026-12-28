# ruff: noqa
"""The final rule of ef_gap_auction for the official print, checked: opening against the Databento cross on days WITHOUT a gap, closing against cross and raw daily close,
the opening print against the other exchanges' opening prints and against its Q twin (same minute). No opening against a later price."""
import glob, os
import numpy as np, pandas as pd
from quantdesk import minute_store as ms
S = os.environ["QUANTDESK_STORE"]; R = S + "/nl_results/center/ef_r01/"
p = pd.concat([pd.read_parquet(f, columns=["label", "date", "side", "x", "p", "s", "c", "t"]) for f in glob.glob(S + "/ext/alpaca_auctions/raw/*.parquet")], ignore_index=True)
assert p.date.max() <= "2021-12-31"
p["date"] = pd.to_datetime(p.date)
def official(side, codes):
    q = p[(p.side == side) & p.c.isin(codes)].assign(r=lambda d: d.c.map({codes[0]: 1, codes[1]: 0}))
    return q.sort_values(["r", "s"]).drop_duplicates(["label", "date"], keep="last")[["label", "date", "x", "p", "s", "c", "t"]]
o, c = official("o", ["O", "Q"]), official("c", ["6", "M"])
print("openings", len(o), "by exchange and code", o.groupby(["x", "c"]).size().to_dict()); print("closings", len(c), c.groupby(["x", "c"]).size().to_dict())
oo = p[(p.side == "o") & (p.c == "O")].sort_values("s"); top = oo.drop_duplicates(["label", "date"], keep="last"); rest = oo[oo.duplicated(["label", "date"], keep="last")]
nx = rest.merge(top[["label", "date", "x", "s", "p"]], on=["label", "date"], suffixes=("", "_top")); nx = nx[nx.x != nx.x_top].groupby(["label", "date"]).agg(s=("s", "max"), st=("s_top", "first"), xt=("x_top", "first"))
print("days with an O print of a second exchange", len(nx), "second over half of the largest", int((nx.s > nx.st / 2).sum()), nx[nx.s > nx.st / 2].groupby("xt").size().to_dict())
q = p[(p.side == "o") & (p.c == "Q")].merge(o[o.c == "O"], on=["label", "date", "x"], suffixes=("", "_o")).sort_values("s").drop_duplicates(["label", "date"], keep="last")
print("same exchange sends O and Q: days", len(q), "price differs", int((q.p != q.p_o).sum()), "size differs", int((q.s != q.s_o).sum()), "years", q.groupby([q.x, q.date.dt.year]).size().to_dict())
k = ms.read_crosses(start="2018-05-01", end=pd.Timestamp("2021-12-31"), adjusted=False, official_only=True); k["label"] = k.ticker.replace({"MYL": "VTRS"})
d = pd.read_parquet(R + "day.parquet", columns=["date", "label", "prevc", "atr_rel", "d_close", "split_day"], filters=[("date", "<=", pd.Timestamp("2021-12-31"))])
z = o.merge(k[["label", "date", "open_cross"]].dropna(), on=["label", "date"]).merge(d, on=["label", "date"])
z = z[(((z.open_cross / z.prevc - 1) / z.atr_rel).abs() < .5) & (((z.p / z.prevc - 1) / z.atr_rel).abs() < .5) & ~z.split_day]; e = (z.p / z.open_cross - 1).abs() * 1e4
print("opening against the cross, days without a gap:", len(z), {f">{b} bp": int((e > b).sum()) for b in (.5, 5, 20, 50)})
y = o.merge(k[["label", "date", "open_cross"]].dropna(), on=["label", "date"]).merge(d, on=["label", "date"]); y = y[~y.split_day]
one = (((y.open_cross / y.prevc - 1) / y.atr_rel).abs() < .5) ^ (((y.p / y.prevc - 1) / y.atr_rel).abs() < .5); print("days on which only one of the two shows a gap:", int(one.sum()))
w = c.merge(k[["label", "date", "close_cross"]].dropna(), on=["label", "date"]); e = (w.p / w.close_cross - 1).abs() * 1e4; print("closing against the cross:", len(w), "over 0.5 bp", int((e > .5).sum()))
w = c.merge(d, on=["label", "date"]); e = (w.p / w.d_close - 1).abs() * 1e4; w["ex"] = w.x.map({"N": "NYSE", "T": "Nasdaq", "Q": "Nasdaq"}).fillna("other"); print("closing against the raw daily close, %:", pd.DataFrame({"ex": w.ex, "equal": e < .5, "over1": e > 100}).groupby("ex").mean().mul(100).round(2).to_dict())
