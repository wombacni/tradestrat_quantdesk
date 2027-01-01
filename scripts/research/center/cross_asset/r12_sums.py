# ruff: noqa: E501
"""Round cross_asset-r12, the three sums: how many new papers are open at once, how much of a small account works, how often
it trades, and what a case must bring before cost. Dates and dollars traded only, no return. Beside it: how papers end.

    python r12_sums.py <scratch folder>       (after r12_lines.py, r12_repair.py)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

COST, HARD = 0.27, 0.65     # % a round trip: one spread (AR, sessions 5 to 39); worse side of the range both ways (0.30 + 0.35)
PFF = 4.7                   # points a year above T-bills, 2015 to 2021 (r04: 2.2 and 10.2% a year, bills 0.8)
COUPON, BILLS = 6.0, 0.8    # % a year: usual yield of the class and mean T-bill rate 2015 to 2021 (r04)


def main(out: Path) -> None:
    t = pd.read_parquet(out / "papers.parquet")
    t = t[t.par25 & t.new & (t["first"] <= "2021-10-31")].copy()
    d = pd.read_parquet(out / "days.parquet", columns=["ticker", "date", "close", "volume"])
    s = pd.DatetimeIndex(np.sort(d.date.unique()))
    s = s[s >= "2015-01-01"]
    d["k"] = d.groupby("ticker").cumcount()
    usd = (d.close * d.volume).where(d.k == 0).groupby(d.ticker).median()   # session 0 only: known before the order of session 1
    t["usd"] = t.ticker.map(usd)
    t["p"] = s.searchsorted(t["first"])
    last = np.array([s.get_loc(x) for x in pd.Series(s, index=s).groupby([s.year, s.month]).max()])
    third = np.array([i for i, x in enumerate(s) if x.weekday() == 4 and 15 <= x.day <= 21 and x.month in (1, 4, 7, 10)])
    sp_end = s.searchsorted(pd.Timestamp("2019-01-18"))

    def index_day(p: int) -> int:
        """the known day on which the funds come: S&P, third Friday of the quarter's month with the reference day passed
        (15 sessions); from February 2019 the month's last session, at least two sessions after the first price"""
        c = [x for x in third if x >= p + 15 and x <= sp_end]
        if p < sp_end and c:
            return c[0]
        c = [x for x in last if x >= p + 2 and x > sp_end]
        return c[0] if c else len(s) - 1

    t["idx"] = [index_day(p) for p in t.p]
    t["wait"] = t.idx - t.p
    for era, q in (("listed 2015 to 2018", t["first"] < "2019"), ("listed 2019 to October 2021", t["first"] >= "2019")):
        print(f"{era}: papers {int(q.sum())}, a year {q.sum() / (4 if '2018' in era else 2.83):.0f}; sessions from first price to the index day, tenths 10 25 50 75 90: {t.wait[q].quantile([.1, .25, .5, .75, .9]).astype(int).tolist()}")
    per = t.groupby(t["first"].dt.to_period("M")).size()
    print("papers a month: middle", per.median(), "fewest", per.min(), "most", per.max(), "| months", len(per))

    folder = out
    gone = set(pd.read_parquet(out / "listing.parquet").query("out").index)
    t = t[~t.ticker.isin(gone)]
    t[["ticker", "first", "kind", "idx", "wait", "usd"]].to_parquet(folder / "index_days.parquet")
    account(t, s, "2015-01-01", "2021-10-31")
    account(t, s, "2019-11-01", "2021-10-31")
    endings(t)


def account(t: pd.DataFrame, s: pd.DatetimeIndex, a0: str, b0: str) -> None:
    t = t[t["first"].between(a0, b0)]
    lo, hi = s.searchsorted(pd.Timestamp(a0)), s.searchsorted(pd.Timestamp(b0))
    big = t.usd > 2e6
    print(f"\nAn account of 25,000 dollars on the papers listed {a0} to {b0}, bought at the close of session 1, idle money in T-bills")
    print(f"papers that trade more than 2 million dollars in session 0 (busy): {big.mean():.0%}")
    rows = []
    for name, ends in {"to the index day": t.idx, "to 10 sessions after it": t.idx + 10, "42 sessions": t.p + 43, "126 sessions": t.p + 127}.items():
        for stake in (.05, .10):
            for sub, q in (("all", slice(None)), ("busy", big)):
                u = pd.DataFrame({"a": t.p + 1, "b": ends})[q if isinstance(q, slice) else q.to_numpy()].sort_values("a")
                openb: list[int] = []
                taken, held = 0, np.zeros(len(s) + 200)
                for a, b in u.itertuples(index=False):
                    openb = [x for x in openb if x > a]
                    if b > a and len(openb) < round(1 / stake):
                        openb.append(b)
                        taken += 1
                        held[a:b] += 1
                yrs = (hi - lo) / 252
                h = held[lo:hi]
                work = h.mean() * stake
                n = taken / yrs
                # lead a case needs, before cost, for 4 points a year above bills: stake*n*(x - cost) + work*(coupon - bills) = 4
                need = (4 - work * (COUPON - BILLS)) / (stake * n) + COST
                pff = (PFF * (1 - work)) / (stake * n) + COST       # level with PFF, when older papers earn what PFF earns
                rows.append({"held": name, "papers": sub, "stake": f"{stake:.0%}", "cases a year": round(n), "open, middle": np.median(h), "open, most": h.max(), "money at work %": round(100 * work), "cost a year %": round(n * stake * COST, 1), "hard %": round(n * stake * HARD, 1),
                             "lead a case before cost for 4 points above bills": round(need, 2), "level with PFF": round(pff, 2), "the two on the hard fill": f"{need + HARD - COST:.2f} {pff + HARD - COST:.2f}"})
    print(pd.DataFrame(rows).to_string(index=False))
    print(f"(cost {COST}% a round trip, hard {HARD}%; coupon {COUPON}%, bills {BILLS}% a year)")



def endings(t: pd.DataFrame) -> None:
    a = t
    life = (a.end - a["first"]).dt.days / 365.25
    print("\nnew papers ended before 2022:", int(life.notna().sum()), "| years of life, quarters", life.quantile([.25, .5, .75]).round(1).tolist())
    for k in ("pfd", "etd"):
        x = a[(a.kind == k) & (a["first"] <= "2016-09-30")]
        y = (x.end - x["first"]).dt.days / 365.25
        print(f"{k}, listed to September 2016 (could reach five years and a quarter): {len(x)}; ended before year 1.9: {(y < 1.9).sum()}, 1.9 to 4.8: {y.between(1.9, 4.8).sum()}, 4.8 to 5.3 (first call day of most): {y.between(4.8, 5.3).sum()}, alive longer: {(~(y <= 5.3)).sum()}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
