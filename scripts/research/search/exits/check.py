# ruff: noqa: E501
"""No outcome is read here. 1. The plain books equal the desk's stored series. 2. Look-ahead: prices after a cut are replaced by
noise; everything held up to and including the day after the cut must be the same. 3. By hand: one stop with a known answer."""

import engine as en
import numpy as np
import pandas as pd
from run import BOOKS, RULES, cash

S = en.pf.STORE / "nl_results/reruns_wave1"


def same_as_desk():
    for b, rid in (("N5", "mom_rot_ndx100_d1"), ("S5", "mom_rot_sp500_d1")):
        p, spec = en.Panel(BOOKS[b][0]), BOOKS[b][1]
        d, *_ = en.simulate(p, spec, p.score(*spec["signal"]), cash(p.days), "2016-08-01")
        old = pd.read_parquet(S / rid / "C_daily.parquet", columns=["net"])["net"].loc["2016-08-01":"2021-12-31"]
        x = pd.concat([d["net"], old], axis=1).dropna()
        gap = (x.iloc[:, 0] - x.iloc[:, 1]).abs()
        print(b, "days", len(x), "correlation", round(x.corr().iloc[0, 1], 5), "days apart by over 1 bp", int((gap > 1e-4).sum()), "largest", round(gap.max(), 5))


def look_ahead():
    rng = np.random.default_rng(1)
    p = en.Panel("ndx")
    spec = BOOKS["N5"][1]
    rf = cash(p.days)
    for cut in ("2018-10-10", "2020-03-12", "2020-03-31"):
        c = int(p.days.searchsorted(pd.Timestamp(cut)))
        q = en.Panel("ndx")
        f = np.exp(np.cumsum(rng.normal(0, 0.05, (len(q.days) - c - 1, q.raw.shape[1])), axis=0))
        raw = q.raw.copy()
        raw[c + 1 :] *= f
        for k in ("open", "high", "low"):
            x = getattr(q, k).copy()
            x[c + 1 :] *= f
            setattr(q, k, x)
        q.setup(raw, np.zeros(raw.shape[1]))
        for name, rule in {"plain": None, **RULES}.items():
            if rule and rule["kind"] == "book":
                a, *_ = en.simulate(p, spec, p.score(126, 21), rf, "2017-01-03")
                b, *_ = en.simulate(q, spec, q.score(126, 21), rf, "2017-01-03")
                x, y = en.book_rule(a["net"], rule), en.book_rule(b["net"], rule)
            else:
                (a, ea, ba), (b, eb, bb) = (en.simulate(z, spec, z.score(126, 21), rf, "2017-01-03", rule) for z in (p, q))
                assert [e[:2] for e in ea if e[0] <= c + 1] == [e[:2] for e in eb if e[0] <= c + 1], (name, cut)
                assert [e[:2] for e in ba if e[0] <= c + 1] == [e[:2] for e in bb if e[0] <= c + 1], (name, cut)
                x, y = a["held"], b["held"]
            assert np.allclose(x.iloc[: x.index.searchsorted(p.days[c]) + 2], y.iloc[: y.index.searchsorted(p.days[c]) + 2]), (name, cut)
    print("look-ahead passed:", len(RULES) + 1, "forms, 3 cuts")


def by_hand():
    days = pd.bdate_range("2015-01-01", "2016-03-31")
    n = len(days)
    c = pd.DataFrame({"A": 100 * 1.002 ** np.arange(n), "B": 100 * 1.001 ** np.arange(n)}, index=days)
    t = days.searchsorted(pd.Timestamp("2016-02-10"))
    c.iloc[t:, 0] = c.iloc[t - 1, 0] * 0.8 * 1.002 ** np.arange(n - t)  # a gap of 20% through a 10% stop
    p = en.Panel(close=c)
    p.low, p.open = c.to_numpy() * 1.0, c.to_numpy() * 1.0
    book = {"n": 1, "weights": "equal"}
    for fill, day_after in (("next_close", 0.002), ("order", 0.0), ("stop_price", 0.0)):
        d, e, _ = en.simulate(p, book, p.score(126, 21), np.zeros(n), "2016-01-04", {"kind": "fixed", "level": 0.10, "ref": "month", "freed": "cash"}, fill, 0)
        print(fill, "day of the gap", round(d["net"].iloc[d.index.searchsorted(days[t])], 4), "next day", round(d["net"].iloc[d.index.searchsorted(days[t]) + 1], 4), "expected", day_after,
              "then", d["net"].iloc[d.index.searchsorted(days[t]) + 2], "sold on", days[e[0][0]].date())


if __name__ == "__main__":
    by_hand()
    same_as_desk()
    look_ahead()
