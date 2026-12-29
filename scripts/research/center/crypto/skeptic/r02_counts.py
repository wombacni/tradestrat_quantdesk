# ruff: noqa: E501
"""Skeptic, crypto-r02: how often do the open readings of cr_new_perp_short matter in 2021 to 2024? Counts of inputs only.

No return, sign, mean, share of wins or share of forced closings of any case is computed or printed.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [str(ROOT / "scripts/nl"), str(ROOT / "src"), str(ROOT / "scripts/research/center/crypto")]
from crypto_base import tables  # noqa: E402
from r02_plan_numbers import basket_rows  # noqa: E402

w = tables.load(pd.Timestamp("2024-12-31"), fine=False, trim=False)
b = w.um
t = pd.DatetimeIndex(b.times)
tr = b.trades > 0
nm = pd.read_csv(ROOT / "scripts/research/center/crypto/newperp/names.csv", keep_default_na=False)
nm = nm[(nm["in"] == "in") & (nm.first_month < "2025")]
ct = tables.coin_table()
ct = ct[ct.market == "um"].set_index("coin").loc[b.names]
sym = ct.symbol.to_numpy()
n = len(t) // 24
q = np.nansum(b.quote[: n * 24].reshape(n, 24, -1), axis=1)
full = tr[: n * 24].reshape(n, 24, -1).all(axis=1)

# --- the plan's cases by its own text, and the cases of r02_plan_numbers.py
rows, no = [], {"symbol not in the tables": [], "no full day in time": [], "under 10 million": [], "segments": []}
for r in nm.itertuples():
    js = np.flatnonzero(sym == r.symbol)
    js = js[b.first[js] < len(t)]
    if not len(js):
        no["symbol not in the tables"].append(r.symbol)
        continue
    if len(js) > 1:
        no["segments"].append(r.symbol)
    j = js[np.argmin(b.first[js])]
    f = b.first[j]
    d0 = f // 24
    by_code = (f + 23) // 24
    cand = [d for d in range(d0, min(d0 + 5, n)) if full[d, j]]
    if not cand:
        no["no full day in time"].append(r.symbol)
        continue
    d = cand[0]
    if q[d, j] < 1e7:
        no["under 10 million"].append(r.symbol)
        continue
    rows.append((r.symbol, j, f, d, by_code, d - d0, q[d, j]))
c = pd.DataFrame(rows, columns=["symbol", "j", "f", "d", "by_code", "after", "usd"])
print("names in, 2021 to 2024:", len(nm), "| cases by the text:", len(c), "|", {k: (len(v), v[:14]) for k, v in no.items()})
print("first full day is the calendar day of the first bar plus:", c.after.value_counts().sort_index().to_dict(), "| other day than in r02_plan_numbers.py:", int((c.d != c.by_code).sum()))
print("first trade in the hour that ends at:", pd.Series(t[c.f].hour).value_counts().sort_index().to_dict())
print("volume within 10% of the floor:", int(c.usd.between(0.9e7, 1.1e7).sum()))
old = {(j) for j in range(b.n) if not (b.continued is not None and b.continued[j]) and 24 * 60 < b.first[j] < len(t)}
print("columns of the tables that r02_plan_numbers.py takes and names.csv does not:", sorted(sym[list(old - set(np.flatnonzero(np.isin(sym, nm.symbol))))]))
print("names whose column the tables call 'continued':", [s for s, j in zip(c.symbol, c.j, strict=True) if b.continued is not None and b.continued[j]])

c["r"] = c.d * 24 + 23
c = c[(c.r + 170 < len(t)) & (t[c.r] >= "2021-01-01")].copy()
c["t"] = t[c.r]
a = c.r.to_numpy() + 1
print("cases that end by 31 December 2024:", len(c), c.t.dt.year.value_counts().sort_index().to_dict())

# --- pauses, ends
still = np.array([(~tr[x: x + 169, j]).sum() for x, j in zip(a, c.j, strict=True)])
print("cases with an hour without a trade between fill and exit:", int((still > 0).sum()), "| hours without a trade in the hour of the fill:", int(sum(~tr[x, j] for x, j in zip(a, c.j, strict=True))),
      "| in the hour of the exit:", int(sum(~tr[x + 168, j] for x, j in zip(a, c.j, strict=True))))
print("   the cases:", [(s, str(y)[:10], int(k)) for s, y, k in zip(c.symbol, c.t, still, strict=True) if k])
top = basket_rows(b, c.r.to_numpy())
leg = [(r, k) for r in c.r for k in top[r]]
gone = [(b.names[k], str(t[r])[:10], int((~tr[r + 1: r + 170, k]).sum())) for r, k in leg if (~tr[r + 1: r + 170, k]).any()]
print("legs of the ten with an hour without a trade while held:", len(gone), "of", len(leg), gone[:25])
print("coins in the ten, times:", pd.Series([b.names[k] for _, k in leg]).value_counts().head(45).to_dict())
print("the new coin itself among the ten:", sum(j in top[r] for r, j in zip(c.r, c.j, strict=True)))

# --- funding stamps
pay = b.funding != 0
print("cases with a funding payment at the hour of the fill:", int(sum(pay[x, j] for x, j in zip(a, c.j, strict=True))), "| at the hour of the exit:", int(sum(pay[x + 168, j] for x, j in zip(a, c.j, strict=True))))
cnt = np.array([pay[x + 1: x + 169, j].sum() for x, j in zip(a, c.j, strict=True)])
print("payments a case in the week (count of non-zero stamps):", pd.Series(cnt).value_counts().sort_index().to_dict())
for lim in (0.0025, 0.005, 0.01, 0.02):
    k = np.array([(np.abs(b.funding[x + 1: x + 169, j]) >= lim).sum() for x, j in zip(a, c.j, strict=True)])
    print(f"cases with a payment of at least {lim:.2%} either way: {int((k > 0).sum())}, such payments {int(k.sum())}")

# --- the account and the clusters
s = pd.Series(c.t.sort_values().to_numpy())
print("open at once: greatest", max(int(((s <= x) & (s > x - pd.Timedelta(days=7))).sum()) for x in s))
open_, took, left = [], 0, 0
for _day, g in c.sort_values(["t", "usd"], ascending=[True, False]).groupby("t"):
    for _ in range(len(g)):
        open_ = [z for z in open_ if z + pd.Timedelta(days=7) > _day]
        if len(open_) < 5:
            open_.append(_day)
            took += 1
        else:
            left += 1
print("account of five places: takes", took, ", leaves", left)
wk = c.groupby(c.t.dt.to_period("W")).size()
print("weeks with a case", len(wk), "| largest", wk.sort_values(ascending=False).head(6).to_dict(), "| cases on Sunday or Monday", int(c.t.dt.dayofweek.isin([6, 0]).sum()))
bins = c.t.dt.year.map(lambda y: y)
print("weeks with a case by year", c.groupby(bins).t.apply(lambda x: x.dt.to_period("W").nunique()).to_dict())
gap = np.array([(c.t[(c.t.dt.to_period("W") != x.to_period("W")) & ((c.t - x).abs() < pd.Timedelta(days=7))]).size for x in c.t])
print("cases that share days with a case of another week:", int((gap > 0).sum()), "of", len(c))
later = c.r + 28 * 24
print("the same coins 28 days on: tables end first", int((later + 170 >= len(t)).sum()), "| coin no longer traded at that hour", int(sum(not tr[x + 1, j] for x, j in zip(later, c.j, strict=True) if x + 170 < len(t))))
