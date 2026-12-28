# ruff: noqa  (checker: cases rebuilt one by one from the raw files; differing ones traced, common ones recomputed)
import glob
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds

ST = Path(os.environ["QUANTDESK_STORE"])
E, S = ST / "ext", ST / "nl_results/center"
CUT = "2021-12-31"
j = pd.read_parquet(S / "ef_gap_auction_check/joined_first.parquet")   # the first run against the program
P = pd.read_parquet(S / "ef_gap_auction/cases.parquet")
P["k"] = np.array([0.75, 1, 1.25, 1.5])[P.rung]


def raw_case(label, day):
    d = pd.Timestamp(day)
    assert d <= pd.Timestamp(CUT)
    a = ds.dataset(str(E / "alpaca_auctions/raw")).to_table(
        filter=(ds.field("label") == label) & (ds.field("date") == day)).to_pandas().drop_duplicates()
    o = a[(a.side == "o") & (a.c == "O")]
    o = o if len(o) else a[(a.side == "o") & (a.c == "Q")]
    c = a[(a.side == "c") & (a.c == "6")]
    c = c if len(c) else a[(a.side == "c") & (a.c == "M")]
    sym = a.symbol.iloc[0]
    o, c = o.sort_values("s").iloc[-1], c.sort_values("s").iloc[-1]
    panel = {f: pd.read_parquet(E / f"us_panel/{f}.parquet", columns=[label], filters=[("date", "<=", pd.Timestamp(CUT))])[label]
             for f in ("price", "high", "low", "close", "open", "volume")}
    i = panel["price"].index.get_loc(d)
    C = panel["price"].iloc[i - 1]
    tr = [max(panel["high"].iloc[x] - panel["low"].iloc[x], abs(panel["high"].iloc[x] - panel["close"].iloc[x - 1]),
              abs(panel["low"].iloc[x] - panel["close"].iloc[x - 1])) for x in range(i - 14, i)]
    atr = np.mean(tr) / panel["close"].iloc[i - 1]
    T = np.median(panel["price"].iloc[i - 20:i] * panel["volume"].iloc[i - 20:i])
    ca = pd.read_parquet(E / "alpaca_daily/corporate_actions.parquet", columns=["type", "symbol", "ex_date", "rate", "special"])
    act = ca[(ca.symbol == sym.replace("-", ".")) & (ca.ex_date == day)]
    div = act[(act["type"] == "cash_dividends")].rate.sum()
    A = C - div
    b = pd.read_parquet(E / f"alpaca_minutes/bars/{label}/{d.year}.parquet", columns=["ts", "close"])
    pre = b[(b.ts >= d + pd.Timedelta("04:00:00")) & (b.ts <= d + pd.Timedelta("09:26:00"))].sort_values("ts")
    x = pre.close.iloc[-1] if len(pre) else np.nan
    return dict(sym=sym, C=C, div=div, A=A, atr=atr, T=T, pre=x, dist=(x / A - 1) / atr, open=o.p, open_t=o.t[11:19], x=o.x,
                size=o.s, close=c.p, actions=list(act["type"]))


def case_line(label, day, side, k):
    r = raw_case(label, day)
    v = r["A"] * (1 - side * k * r["atr"]) * 100
    lim = (np.floor(round(v, 6)) if side == 1 else np.ceil(round(v, 6))) / 100
    fill = side * (lim - r["open"]) >= 0.01 - 1e-9
    ret = side * (r["close"] / r["open"] - 1) * 1e4
    cost = max(7.0, 1 + 50 * np.sqrt(100 * 2500 / r["T"]))
    return r, lim, bool(fill), ret, cost


print("===== ten common cases, recomputed from raw files (seed 7)")
common = j[j._merge == "both"].sample(10, random_state=7).sort_values("date")
worst = 0
for _, q in common.iterrows():
    day = str(q.date.date())
    r, lim, fill, ret, cost = case_line(q.label, day, int(q.side), float(q.k))
    pr_ = P[(P.date == q.date) & (P.label == q.label) & (P.side == q.side) & (P.k == q.k)].iloc[0]
    d = max(abs(lim - pr_.limit), abs(r["open"] - pr_.px), abs(r["close"] - pr_.exit), abs(ret - pr_.raw) / 100, abs(cost - pr_.cost))
    worst = max(worst, d)
    print(f"{day} {q.label:6s} side {int(q.side):+d} k {q.k}: A {r['A']:.3f} atr {r['atr']:.4f} 9:27 {r['pre']:.3f} dist {r['dist']:.2f} limit {lim:.2f} "
          f"open {r['open']} ({r['x']} {r['open_t']}Z) filled {fill} close {r['close']} signed {ret:.1f} cost {cost:.1f} | program limit {pr_.limit} raw {pr_.raw:.1f} cost {pr_.cost:.1f}")
print("largest deviation from the program", round(float(worst), 6))

print("===== differing cases: one per stock-day")
M = pd.read_parquet(S / "ef_gap_auction_check/stockday.parquet").set_index(["date", "label"])
X = pd.read_parquet(S / "ef_gap_auction/market.parquet").set_index(["date", "label"])
left = j[j._merge == "left_only"].drop_duplicates(["date", "label"])
for _, q in left.iterrows():
    key = (q.date, q.label)
    m, x = M.loc[key], X.loc[key]
    raw_gap = x.raw_open / x.raw_before - 1
    print(f"program only {q.date.date()} {q.label:6s} side {int(q.side):+d}: div {m['div']} of {m.C}, raw step {raw_gap:.4f}, less dividend {x.raw_open / (x.raw_before - x['div']) - 1:.4f}, "
          f"panel step {m.pgap:.4f}; results own/program {bool(m.results)}/{bool(x.res_known)}; usual own/program {m.usual_size:.0f}/{x.usual:.0f}, print {m.oo_size:.0f}")
right = j[(j._merge == "right_only")].drop_duplicates(["date", "label"])
print("own only: stock-days", len(right), right.label.value_counts().to_dict())
for _, q in right[~right.label.isin(["SKYD", "VMRK"])].iterrows():
    key = (q.date, q.label)
    m, x = M.loc[key], X.loc[key]
    print(f"own only {q.date.date()} {q.label:6s}: results own/program {bool(m.results)}/{bool(x.res_known)}; usual own/program {m.usual_size:.0f}/{x.usual:.0f}, print {m.oo_size:.0f}; div {m['div']}/{x['div']}")
