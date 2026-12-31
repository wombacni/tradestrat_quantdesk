# ruff: noqa: E501
"""events_flow-r08: goes through the minute bars of the members of the day and writes down (1) every hole of the finder, (2) falls and rises of the same size, first of the day, paused or not.

Of what follows a hole only the opening price and the volume of the reopening bar are kept; of a comparison case the first price five minutes later. No return after either.
`python r08_build.py` reads 2016 to 2021. `python r08_build.py funds` takes the 300 funds of the archive instead (they exist today: a leaning list). `python r08_build.py later` counts 2022 to 2026 and keeps no price at all.
Output: $QUANTDESK_STORE/nl_results/center/ef_r08/{holes,falls}[_later].parquet (not for git). Two processes."""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import r08_find as f
from r08_common import LIM, OUT, ROOT, S

from quantdesk import minute_store as ms
from quantdesk.store import ticker_to_file

sys.path.insert(0, str(ROOT / "scripts/research/search/intraday_stocks"))
import lib as il

LATER, FUNDS = "later" in sys.argv[1:], "funds" in sys.argv[1:]
FIRST, LAST = (pd.Timestamp("2016-01-01"), LIM) if not LATER else (LIM, pd.Timestamp("2026-12-23"))
PRICES = ["last", "re_open", "ref", "p_then", "p_five"]


def one(job):
    label, grp, ends = job
    d = S / "ext/alpaca_minutes/bars" / ticker_to_file(label)
    H, F, days = [], [], 0
    for y in range(FIRST.year, (LAST - pd.Timedelta(days=1)).year + 1):
        p = d / f"{y}.parquet"
        if not p.exists():
            continue
        b = pd.read_parquet(p, columns=["ts", "open", "high", "low", "close", "volume", "vwap"], filters=[("ts", ">=", FIRST), ("ts", "<", LAST)])
        if b.empty:
            continue
        assert b.ts.max() < LAST
        b["date"] = b.ts.dt.normalize()
        b["m"] = b.ts.dt.hour * 60 + b.ts.dt.minute
        b = b[(b.m >= f.OPEN) & (b.m < b.date.map(ends)) & b.date.isin(grp.index)].sort_values("ts").drop_duplicates("ts")
        if b.empty:
            continue
        dt, m = b.date.to_numpy(), b.m.to_numpy()
        op, hi, lo, cl, vo, vw = (b[c].to_numpy(float) for c in ("open", "high", "low", "close", "volume", "vwap"))
        cut = np.flatnonzero(np.r_[True, dt[1:] != dt[:-1], True])
        # cheap look first: can the move of 3.5% against a five-minute mean be there at all?
        s = pd.Series(hi).rolling(8, min_periods=1).max().to_numpy() / pd.Series(lo).rolling(8, min_periods=1).min().to_numpy()
        for i, j in zip(cut[:-1], cut[1:], strict=True):
            days += 1
            date = pd.Timestamp(dt[i])
            e = np.diff(m[i:j]) - 1
            wide = (s[i:j] >= 1.034).any()
            if not wide and not (e >= 4).any() or j - i < 5:
                continue
            a = (m[i:j], op[i:j], hi[i:j], lo[i:j], cl[i:j], vo[i:j], vw[i:j])
            end = ends[date]
            if (j - i) >= .6 * (end - f.OPEN):
                for h in f.holes(date, *a, end=end):
                    if h["empty"] >= 4 or max(-h["dn"], h["up"]) >= .034:
                        H.append(dict(h, label=label, grp=int(grp[date]), end=end))
            if wide:
                dn, up = f.moves(*a[:4], a[6])
                for side, z in ((-1, -dn), (1, up)):
                    band = np.array([.10 if f.double(date, x) else .05 for x in a[0]])
                    k = np.flatnonzero(z >= f.SHARE * band)
                    if not len(k):
                        continue
                    k = k[0]
                    t = a[0][k]
                    q = np.flatnonzero(a[0] >= t + 6)                       # first trade once five whole minutes have gone by
                    after = a[0][(a[0] >= t) & (a[0] <= t + 25)]
                    gap = np.diff(after).max() - 1 if len(after) > 1 else 99
                    F.append(dict(date=date, label=label, grp=int(grp[date]), side=side, t=int(t), size=z[k], band=band[k], lively=(j - i) / (end - f.OPEN), hole_after=int(gap),
                                  ref=a[4][k] / (1 + side * z[k]), p_then=a[4][k], p_five=a[1][q[0]] if len(q) else np.nan, t_five=int(a[0][q[0]]) if len(q) else -1,
                                  v_five=a[5][q[0]] if len(q) else np.nan, usd_day_so_far=float((a[5][:k + 1] * a[6][:k + 1]).sum()), end=end))
    return H, F, days


def main():
    cal = ms.sessions(FIRST, LAST - pd.Timedelta(days=1), source="alpaca")
    cal = cal[cal.index < LAST]
    ends = pd.Series(np.where(cal.early_close, 780, 960), index=cal.index).to_dict()
    mem = il.members(cal.index)
    man = pd.read_csv(S / "ext/alpaca_minutes/manifest.csv", usecols=["label", "group"])
    jobs = []
    for label in man[man.group == "etf"].label if FUNDS else []:
        jobs.append((label, pd.Series(9, index=cal.index), ends))
    for label in man[man.group != "etf"].label if not FUNDS else []:
        if label in mem.columns and mem[label].any():
            g = mem[label]
            jobs.append((label, g[g > 0], ends))
    print("labels", len(jobs), "member-days", int((mem > 0).sum().sum()), flush=True)
    H, F, n = [], [], 0
    with ProcessPoolExecutor(2) as ex:
        for i, (h, q, d) in enumerate(ex.map(one, jobs, chunksize=4)):
            H += h
            F += q
            n += d
            if i % 300 == 299:
                print(i + 1, len(H), len(F), flush=True)
    H, F = pd.DataFrame(H), pd.DataFrame(F)
    assert H.date.max() < LAST and F.date.max() < LAST
    tail = "_funds" * FUNDS + "_later" * LATER
    if LATER:
        H, F = H.drop(columns=PRICES, errors="ignore"), F.drop(columns=PRICES, errors="ignore")
    H.to_parquet(OUT / f"holes{tail}.parquet", index=False)
    F.to_parquet(OUT / f"falls{tail}.parquet", index=False)
    print("share-days with bars", n, "holes", len(H), "moves", len(F))


if __name__ == "__main__":
    main()
