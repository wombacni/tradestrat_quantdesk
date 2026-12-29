# ruff: noqa: E501
"""Step 1 of `ca_hl_accounts`: is the hourly funding table a full picture of all holdings? Counts and sizes only, no gain, no return.

    python hl_step1_check.py <folder of hl_step1_load.py>
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

F = Path(sys.argv[1])
DAYS = ["2025-12-15", "2026-06-15", "2026-11-15"]


def kind(c):
    return "spot" if c[0] == "@" or "/" in c else "outcome" if c[0] == "#" else "hip3" if ":" in c else "perp"


def fills(d, h):
    t = pd.read_parquet(F / f"f_{d}_{h}.pq")
    names = pd.Series(t.coin.unique())
    t["kind"] = t.coin.map(dict(zip(names, names.map(kind), strict=True)))
    t["signed"] = np.where(t.side == "B", t.sz, -t.sz)
    return t


def held(d):
    h = pd.read_parquet(F / f"h_{d}.pq")
    names = pd.Series(h.coin.unique())
    h["kind"] = h.coin.map(dict(zip(names, names.map(kind), strict=True)))
    return h


def same(a, b):
    return np.isclose(a, b, rtol=1e-9, atol=1e-7)


for d in DAYS:
    h, f = held(d), fills(d, "08")
    f = f[f.kind.isin(["perp", "hip3"])]
    at = h.time.iloc[0]
    print(f"\n== {d}: rows {len(h):,}, accounts {h.user.nunique():,}, markets {h.coin.nunique()}, all at {at}")
    # 1. long and short of every market must cancel, because each contract has two sides
    g = h.groupby("coin").szi
    net, gross = g.sum(), g.apply(lambda x: x.abs().sum())
    gap = (net.abs() / gross).sort_values()
    print("1. long against short by market, gap as share of both: median", f"{gap.median():.1e}", "largest", f"{gap.max():.1e}", "markets over 1 in 10,000:", int((gap > 1e-4).sum()), gap[gap > 1e-4].tail(5).round(4).to_dict())
    # 2. against the open interest the exchange states (one side), same minute
    p = F / f"c_{d}.pq"
    if p.exists():
        c = pd.read_parquet(p)
        c = c[c.time == at.floor("min")].set_index("coin").open_interest
        x = pd.concat([gross, c], axis=1, keys=["ours", "theirs"]).dropna()
        x = x[x.theirs > 0]
        r = x.ours / x.theirs - 1
        print("2. both sides added, against the stated open interest: markets", len(x), "median gap", f"{r.median():.1e}", "largest", f"{r.abs().max():.1e}", "in ours only", sorted(set(gross[gross > 0].index) - set(c.index))[:4], "in theirs only", int((c[~c.index.isin(gross.index)] > 0).sum()))
    # 3. position before the first fill after the snapshot against the snapshot
    a = f[f.time > at]
    first = a.groupby(["user", "coin"]).time.transform("min")
    one = a[a.time == first].copy()
    s = h.set_index(["user", "coin"]).szi
    one["snap"] = s.reindex(pd.MultiIndex.from_frame(one[["user", "coin"]])).to_numpy()
    one["ok"] = same(one.start_position, one.snap.fillna(0))
    k = one.groupby(["user", "coin"]).agg(ok=("ok", "any"), row=("snap", lambda x: x.notna().any()), zero=("start_position", lambda x: (x.abs() < 1e-9).any()), kind=("kind", "first"), vault=("vault", "any"), wait=("time", "min"))
    print(f"3. account-markets with a fill after the snapshot {len(k):,}, accounts {k.index.get_level_values(0).nunique():,}: position before = snapshot in {k.ok.mean():.4%}; held, has a row and equal {int((k.row & k.ok).sum()):,}; flat and no row {int((~k.row & k.ok).sum()):,}")
    bad = k[~k.ok]
    print("   not equal", len(bad), "of them without a row", int((~bad.row).sum()), "with a row", int(bad.row.sum()), "by kind", bad.kind.value_counts().to_dict(), "seconds after the snapshot, median", round((bad.wait - at).dt.total_seconds().median(), 1) if len(bad) else "-")
    if len(bad):
        m = bad.reset_index()
        m["market has rows"] = m.coin.isin(h.coin)
        print("   by market:", m.groupby(["coin", "row", "market has rows"]).size().sort_values(ascending=False).head(8).to_dict())
    # 4. do the fills of an account follow one another without a hole?
    z = a.sort_values(["user", "coin", "time"], kind="stable")
    fst = z.drop_duplicates(["user", "coin"]).set_index(["user", "coin"]).start_position
    v = z.groupby(["user", "coin"]).agg(n=("sz", "size"), move=("signed", "sum"))
    last = z.drop_duplicates(["user", "coin"], keep="last").set_index(["user", "coin"])
    end = last.start_position + last.signed
    # order inside one millisecond is not always the order of the file: compare sums, the freshest and oldest rows by reach
    ok = same(fst + v.move, end)
    print(f"4. first position + all fills = position after the last fill, file order: {ok.mean():.2%} of account-markets; of those with one fill a millisecond:", end=" ")
    single = ~z.duplicated(["user", "coin", "time"], keep=False).groupby([z.user, z.coin]).any()
    print(f"{ok[single.reindex(v.index).to_numpy()].mean():.3%} of {int(single.sum()):,}")
    # 5. sign
    w = a[a.dir.isin(["Close Short", "Close Long"])]
    print("5. sign of the position before a closing: 'Close Long' above zero", f"{(w[w.dir == 'Close Long'].start_position > 0).mean():.4%}", "'Close Short' below zero", f"{(w[w.dir == 'Close Short'].start_position < 0).mean():.4%}")
    print("   rows with zero funding rate", int((h.funding_rate == 0).sum()), "rows with size zero", int((h.szi == 0).sum()), "smallest holdings in the table: share under one unit", round((h.szi.abs() < 1).mean(), 2))
