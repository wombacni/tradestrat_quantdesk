# ruff: noqa
"""What the opening prints look like among themselves (exchange, code, size, time, price of one print against another print of the SAME minute). No later price."""
import glob, os
import numpy as np, pandas as pd
S = os.environ["QUANTDESK_STORE"]
p = pd.concat([pd.read_parquet(f, columns=["label", "date", "side", "t", "x", "p", "s", "c"]) for f in glob.glob(S + "/ext/alpaca_auctions/raw/*.parquet")], ignore_index=True)
assert p.date.max() <= "2021-12-31"
ex = pd.read_csv(S + "/nl_results/center/ef_r01/exchange.csv", index_col=0).iloc[:, 0]
p = p[p.side == "o"].drop_duplicates(); p["ex"] = p.label.map(ex).fillna("unknown")
p["m"] = (pd.to_datetime(p.t, utc=True, format="ISO8601").dt.tz_convert("America/New_York") - pd.to_datetime(p.date).dt.tz_localize("America/New_York")).dt.total_seconds() / 60 - 570
days = p.groupby("ex").apply(lambda g: g[["label", "date"]].drop_duplicates().shape[0], include_groups=False)
g = p.groupby(["ex", "x", "c"]); t = pd.DataFrame({"rows": g.size(), "size p10": g.s.quantile(.1), "p50": g.s.median(), "minute p50": g.m.median(), "p95": g.m.quantile(.95)}).reset_index()
t["share of days"] = (t.rows / t.ex.map(days)).round(3); print(t[t["share of days"] > .02].round(1).to_string(index=False))
for e, x in (("NYSE", "N"), ("NASDAQ", "Q"), ("NASDAQ", "T")):
    a = p[(p.ex == e) & (p.x == x)]
    q = a[a.c == "Q"].sort_values("s").drop_duplicates(["label", "date"], keep="last"); o = a[a.c == "O"].sort_values("s").drop_duplicates(["label", "date"], keep="last")
    z = q.merge(o, on=["label", "date"], how="outer", suffixes=("_q", "_o"))
    b = z.dropna(subset=["p_q", "p_o"]); y = b.date.str[:4]
    print(f"\n{e} {x}: Q and O {len(b)}, only Q {z.p_o.isna().sum()}, only O {z.p_q.isna().sum()}; price equal {(b.p_q == b.p_o).mean():.4f}; size equal {(b.s_q == b.s_o).mean():.4f}; same minute {((b.m_q - b.m_o).abs() < 1).mean():.4f}; by year equal price", (b.p_q == b.p_o).groupby(y).mean().round(4).to_dict())
    # largest opening print of any other exchange that day
    oth = p[(p.ex == e) & (p.x != x)].groupby(["label", "date"]).s.max().rename("oth").reset_index(); w = b.merge(oth, on=["label", "date"], how="left")
    print("  O size at least that of every other exchange's opening print:", round((w.s_o >= w.oth.fillna(0)).mean(), 4), " minute of O: p50 %.2f p90 %.1f p99 %.1f" % tuple(b.m_o.quantile([.5, .9, .99])), " before 9:30:", int((b.m_o < 0).sum()))
