# ruff: noqa  (exploratory research code)
"""Task 5, part 2: unlisted corporate events and bad prints, and the exclusion rule as ordered steps. To 2021-12-31. Counts only."""
import numpy as np
import pandas as pd

from data_open import END, OUT, STORE, limit, load, show

d = load()
p = {f: pd.read_parquet(STORE / f"ext/us_panel/{f}.parquet", filters=[("date", "<=", END)]) for f in ("open", "close", "price")}
assert p["close"].index.max() <= END
# overnight step of the repaired panel (dividends, splits, spin-offs taken out) and the as-traded step
pg = (p["open"] / p["close"].shift(1) - 1).stack().rename("p_gap").rename_axis(["date", "label"]).reset_index()
d = d.merge(pg, on=["date", "label"], how="left")
g = d.groupby("label")
d["gap"] = d.d_open / d.prevc - 1
d["y_close"], d["y_auct"], d["y_date"] = g.d_close.shift(1), g.auct.shift(1), g.date.shift(1)
same = d.y_date == d.prevdate
el = (d.grp > 0) & (d.date >= "2017-02-01")

F = {
    "raw step and panel step differ by >3 points (event not in the split list)": ~d.split_day & ((d.gap - d.p_gap).abs() > .03),
    "daily close of D-1 differs >3% from its closing-auction bar": same & ((d.y_close / d.y_auct - 1).abs() > .03),
    "daily open differs >15% from the large print of the first 15 minutes": (d.d_open / d.big_vwap - 1).abs() > .15,
}
for n, f in F.items():
    q = d[el & f]
    print(f"{n}: stock-days {len(q)}, A k=1 among them {int((q.d_open <= limit(q, 1)).sum())}, k=2 {int((q.d_open <= limit(q, 2)).sum())}")
    print("   first examples (label date):", ", ".join(f"{r.label} {r.date.date()}" for r in q[q.gap.abs() > .12].sort_values('date').head(40).itertuples()))
for t, a in (("WYN", "2018-06-01"), ("GRUB", "2021-06-15"), ("TGNA", "2017-06-01"), ("JWN", "2018-03-27"), ("JWN", "2018-03-26"), ("ARNC", "2020-04-01")):
    q = d[(d.label == t) & (d.date == a)]
    if len(q):
        r = q.iloc[0]
        print(t, a, "raw", round(r.gap, 3), "panel", round(r.p_gap, 3), "split_day", r.split_day, "prevclose vs auction", round(r.y_close / r.y_auct - 1, 3))

steps = [("1 member of the day with a daily open, an earlier close and a 14-day ATR", ~(d.d_open.notna() & (d.prevc > 0) & (d.atr_rel > 0))),
         ("2 price at the last close at least 5 USD", d.prevc < 5),
         ("3 split or spin-off ex-date in the action list (published before)", d.split_day),
         ("4 early close (calendar)", d.early_close),
         ("5 repair: as-traded and panel overnight step differ by >3 points", (d.gap - d.p_gap).abs() > .03),
         ("6 repair: daily close of D-1 >3% from its closing-auction bar", same & ((d.y_close / d.y_auct - 1).abs() > .03)),
         ("7 repair: daily open >15% from the large print of the first 15 minutes", (d.d_open / d.big_vwap - 1).abs() > .15)]
left = d[el]
out = []
for n, f in steps:
    f = f.reindex(left.index).fillna(False).astype(bool)
    out.append({"step": n, "dropped": int(f.sum()), "A k=1 among them": int((left.d_open[f] <= limit(left[f], 1)).sum()), "A k=2": int((left.d_open[f] <= limit(left[f], 2)).sum())})
    left = left[~f]
out.append({"step": "left", "dropped": len(left), "A k=1 among them": int((left.d_open <= limit(left, 1)).sum()), "A k=2": int((left.d_open <= limit(left, 2)).sum())})
show(out, "exclusion rule", "t5_rule.csv")

# the panel's close-to-close step on action-list days: broken where it is far from any plausible move (TGNA 2017-06-01, WRK 2016-05-16)
pr = (p["close"] / p["close"].shift(1) - 1).stack().rename("p_ret").rename_axis(["date", "label"]).reset_index()
x = d.merge(pr, on=["date", "label"], how="left")
broken = x[x.split_day & (x.p_ret.abs() > .3)]
print("action-list days of member-labels 2016-2021 where the panel's close return exceeds 30%:", len(broken), "of", int(x.split_day.sum()), "; labels",
      ", ".join(f"{r.label} {r.date.date()} panel {r.p_ret:+.0%} traded {r.d_close / r.y_close - 1:+.0%}" for r in broken.sort_values("date").itertuples()))
days = pd.DatetimeIndex(sorted(x.date.unique()))
bad = {(r.label, days[j]) for r in broken.itertuples() for j in range(days.get_loc(r.date) + 1, min(days.get_loc(r.date) + 15, len(days)))}
f = pd.Series([(l, t) in bad for l, t in zip(left.label, left.date)], index=left.index)
print("step 3b (14 sessions after such a day, ATR contaminated): dropped", int(f.sum()), "A k=1", int((left.d_open[f] <= limit(left[f], 1)).sum()), "A k=2",
      int((left.d_open[f] <= limit(left[f], 2)).sum()), "; median ATR/price there", round(left.atr_rel[f].median(), 3), "vs all", round(left.atr_rel.median(), 3))
