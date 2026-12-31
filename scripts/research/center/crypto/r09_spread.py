# ruff: noqa: E501, B905
"""crypto-r09: half spread and dollars at the best price around the 60 drawn stamps. No price move is computed.

    python r09_spread.py     -> notes/crypto-r09_spread.txt
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd
import r09_scatter2 as two

STORE = Path(os.environ["QUANTDESK_STORE"])
QUOTES, OUT = STORE / "ext/cr_funding_minutes/quotes", STORE / "nl_results/center/crypto/r09"
NOTE = two.NOTE.with_name("crypto-r09_spread.txt")
WINDOWS = {"-60 to -30 min": (-3600, -1800), "-6 to -5 min": (-360, -300), "-1 to 0 min": (-60, 0), "0 to 15 s": (0, 15), "15 to 60 s": (15, 60),
           "1 to 2 min": (60, 120), "5 to 6 min": (300, 360), "10 to 15 min": (600, 900), "30 to 60 min": (1800, 3600)}


def one(q: pd.DataFrame, stamp: pd.Timestamp) -> dict:
    """Time-weighted half spread in bp and middle dollars at the thinner side, by window."""
    t = (q.transaction_time.to_numpy() - stamp.value // 10**6) / 1000
    bid, ask = q.best_bid_price.to_numpy(), q.best_ask_price.to_numpy()
    hs = 1e4 * (ask - bid) / (ask + bid)
    thin = np.minimum(bid * q.best_bid_qty.to_numpy(), ask * q.best_ask_qty.to_numpy())
    out = {}
    for w, (a, b) in WINDOWS.items():
        i, j = max(np.searchsorted(t, a, "right") - 1, 0), np.searchsorted(t, b, "left")
        if j <= i:
            continue
        edge = np.clip(np.r_[t[i:j], b], a, b)
        dt = np.diff(edge)
        if dt.sum() < 0.5 * (b - a):
            continue
        out[w] = (hs[i:j] * dt).sum() / dt.sum()
        out[w + " usd"] = np.exp((np.log(np.maximum(thin[i:j], 1)) * dt).sum() / dt.sum())
    return out


def main() -> None:
    lines = []

    def say(s: str) -> None:
        lines.append(s)
        print(s)

    s = pd.read_csv(OUT / "quote_stamps.csv", parse_dates=["stamp"])
    rows = []
    for x in s.itertuples():
        days = pd.date_range((x.stamp - pd.Timedelta("65min")).normalize(), (x.stamp + pd.Timedelta("60min")).normalize())
        files = [QUOTES / f"{x.plain}-{d:%Y-%m-%d}.parquet" for d in days]
        if not all(f.exists() for f in files):
            say(f"left out, a file is missing: {x.plain} {x.stamp}")
            continue
        q = pd.concat([pd.read_parquet(f) for f in files]).sort_values("transaction_time", kind="stable")
        rows.append({"plain": x.plain, "stamp": x.stamp, **one(q[q.best_bid_price > 0], x.stamp)})
    r = pd.DataFrame(rows)
    ref = "-60 to -30 min"
    say(f"{len(r)} stamps, {r.plain.nunique()} contracts, {r.stamp.min()} to {r.stamp.max()}")
    say("window | stamps | half spread bp: middle, mean, 90% | over the reference: middle, ratio of means | dollars at the thinner best price: 10%, middle | under 1,000 / 5,000")
    factor = {}
    for w in WINDOWS:
        v = r[list({w, ref})].dropna()
        u = r[w + " usd"].dropna()
        factor[w] = v[w].sum() / v[ref].sum()
        say(f"{w:15s} {len(v):3d} | {v[w].median():5.1f} {v[w].mean():5.1f} {v[w].quantile(.9):5.1f} | {(v[w] / v[ref]).median():4.2f} {factor[w]:4.2f} | {u.quantile(.1):6.0f} {u.median():7.0f} | {(u < 1000).mean():4.0%} {(u < 5000).mean():4.0%}")
    r["table"] = two.spread(r) * 1e4
    say(f"\nhourly table on the same stamps: middle {r.table.median():.1f}, mean {r.table.mean():.1f}; quotes over table, ratio of means {r[ref].sum() / r.table.sum():.2f}, rank correlation {r[ref].corr(r.table, method='spearman'):.2f}")
    t = pd.read_parquet(OUT / "stamps.parquet")
    t = t[(t.day >= 1e6) & (t.before5 >= 1e5) & t.stamp.between("2021-01-01", "2024-12-31 20:00") & (t.rate <= -0.002)].reset_index(drop=True)
    level = r[ref].sum() / r.table.sum()
    t["hs"] = two.spread(t) * 1e4 * level
    say("\nround trip, 10 bp fees and two half spreads, carried over; mean over stamps (middle)")
    trips = {"in 5 min before, out 1 min after": ("-6 to -5 min", "1 to 2 min"), "in 5 min before, out 5 min after": ("-6 to -5 min", "5 to 6 min"),
             "in 1 min after, out 10 min after": ("1 to 2 min", "10 to 15 min"), "in 5 min after, out 30 min after": ("5 to 6 min", "30 to 60 min")}
    for z in (0.002, 0.003, 0.005):
        for lab, y in (("2021-2023", t.stamp < "2024"), ("2024", t.stamp >= "2024")):
            m = (t.rate <= -z) & y
            say(f"rate <= -{z:.1%} {lab}: " + "; ".join(f"{k}: {10 + t.hs[m].mean() * (factor[a] + factor[b]):.1f} ({10 + t.hs[m].median() * (factor[a] + factor[b]):.1f})" for k, (a, b) in trips.items()))
    r.to_parquet(OUT / "spread.parquet", index=False)
    NOTE.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
