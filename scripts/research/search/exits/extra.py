# ruff: noqa: E501
"""Written after the main table was seen; no new rule. 1. The 10% stop on N5 rebuilt with the separate code of hzz.py. 2. Intervals for the largest loss
and the Sharpe ratio against the same average exposure. 3. How many intervals miss zero. 4. Fall and rebound together. 5. Mean of all position stops."""

import engine as en
import hzz
import numpy as np
import pandas as pd
from run import BOOKS, END, SAMPLES, cash, gated

out = pd.read_pickle(en.OUT / "paths.pkl")


def rebuild():
    p, rf = en.Panel("ndx"), None
    rf = cash(p.days)
    s = p.score(*BOOKS["N5"][1]["signal"])
    ends = np.flatnonzero(p.month_end)
    ends = ends[(p.days[ends] >= "2016-07-29")]
    for name, level in (("a1", 0.10), ("a2", 0.15)):
        for fill in ("next_close", "order", "stop_price"):
            v = [hzz.leg(p, a, b, en.rank(p, s, a - 1)[:5], rf, 1, level, fill)[0] for a, b in zip(ends[:-1], ends[1:], strict=True)]
            x = pd.Series(np.concatenate([q[1:] / q[:-1] - 1 for q in v]), p.days[ends[0] + 1 : ends[-1] + 1])
            y = out["N5", name, fill]["gross"].loc[x.index]
            print(name, fill, "days", len(x), "largest gap", f"{(x - y).abs().max():.1e}", "days apart by over 1 bp", int(((x - y).abs() > 1e-4).sum()))


def dd(m):
    w = np.cumprod(1 + m, axis=1)
    return (w / np.maximum.accumulate(np.maximum(w, 1.0), axis=1) - 1).min(1)


def losses(draws=4000):
    rng, rows = np.random.default_rng(0), []
    for smp, b in (("clean", "M10"), ("clean", "P20"), ("long", "I5"), ("old", "M10"), ("old", "P20")):
        a, z = SAMPLES[smp][b], END[smp]
        for flt in (False, True):
            def get(name, b=b, flt=flt):
                return gated(out, b, name, "next_close") if flt else out[b, name, "next_close"]
            base = get("plain").loc[a:z]
            rf = pd.Series(cash(base.index), base.index)
            n = len(en.monthly(rf))
            at = ((rng.integers(0, n, (draws, n // 6 + 1))[:, :, None] + np.arange(6)).reshape(draws, -1)[:, :n]) % n
            f = en.monthly(rf).to_numpy()
            for name in en.PLAN["rules"]:
                x = get(name).loc[a:z]
                _, same = en.share(x, base, rf)
                m, s = en.monthly(x["net"]).to_numpy(), en.monthly(same).to_numpy()
                d = (dd(m[at]) - dd(s[at])) * 100
                sh = [(q[at] - f[at]).mean(1) / (q[at] - f[at]).std(1) * 12**0.5 for q in (m, s)]
                rows.append({"sample": smp, "book": b, "filter": flt, "rule": name, "loss_saved": (en.pf.max_dd(x["net"]) - en.pf.max_dd(same)) * 100, "lo": np.percentile(d, 2.5), "mid": np.median(d), "hi": np.percentile(d, 97.5),
                             "sharpe_change": en.pf.sharpe(x["net"], rf) - en.pf.sharpe(same, rf), "s_lo": np.percentile(sh[0] - sh[1], 2.5), "s_hi": np.percentile(sh[0] - sh[1], 97.5)})
    d = pd.DataFrame(rows)
    d.to_csv(en.HERE / "losses.csv", index=False, float_format="%.3f")
    en.log_trials([{"idea": "ex_check", "variant": f"loss and Sharpe interval {r.rule}{' + filter' if r.filter else ''}", "book": r.book, "period": r.sample, "figure": f"loss saved {r.loss_saved:.1f} ({r.lo:.1f} to {r.hi:.1f}), Sharpe {r.sharpe_change:.2f} ({r.s_lo:.2f} to {r.s_hi:.2f})"} for r in d.itertuples()])
    print(d.round(2).to_string(index=False))


def counts():
    d = pd.read_csv(en.HERE / "results.csv")
    d = d[(d.fill == "next_close") & ~d.rule.isin(["plain", "weekly"])]
    d = d.assign(above=d.lo > 0, below=d.hi < 0, pos=d.gain > 0, se=(d.hi - d.lo) / 3.92)
    print(d.groupby(["filter", "sample"])[["pos", "above", "below"]].agg(["sum", "count"]).to_string())
    print(d[(d.lo > 0) | (d.hi < 0)][["sample", "book", "filter", "rule", "gain", "lo", "hi", "half1", "half2"]].round(1).to_string(index=False))
    q = d[(d["sample"] == "clean") & ~d["filter"] & d.book.isin(["M10", "P20"])]
    print("detectable, points a year (2.8 errors):", (2.8 * q.set_index(["book", "rule"]).se).round(1).unstack(0).T.to_string())


def pooled():
    """All six position stops (a, b) as one figure, and fall plus rebound."""
    for smp, b in (("clean", "M10"), ("clean", "P20"), ("clean", "P20_400"), ("clean", "P20_600"), ("long", "I5"), ("old", "M10"), ("old", "P20")):
        a, z = SAMPLES[smp][b], END[smp]
        base = out[b, "plain", "next_close"].loc[a:z]
        rf = pd.Series(cash(base.index), base.index)
        t = []
        for k in ("a1", "a2", "a3", "b1", "b2", "b3"):
            x = out[b, k, "next_close"].loc[a:z]
            t.append(en.monthly(x["net"]) - en.monthly(en.share(x, base, rf)[1]))
        g = en.boot(sum(t) / 6)
        print(smp, b, "mean of six stops", {k: round(v, 2) for k, v in g.items()})
        en.log_trials([{"idea": "ex_check", "variant": "mean of the six position stops", "book": b, "period": smp, "figure": f"gain at same exposure {g['gain']:.2f} ({g['lo']:.1f} to {g['hi']:.1f})"}])
    for lo, hi, books in (("2008-01-01", "2009-05-31", ("M10", "P20", "I5")), ("2020-02-20", "2020-05-31", ("M10", "P20", "I5")), ("2018-10-01", "2019-03-31", ("M10", "P20", "I5")), ("1929-09-01", "1932-08-31", ("I5",)), ("1987-08-25", "1987-12-31", ("I5",))):
        print(lo, hi, {b: {k: round(((1 + out[b, k, "next_close"]["net"].loc[lo:hi]).prod() - 1) * 100) for k in ("plain", "a1", "a2", "b1", "b2", "b3", "d1", "e1", "f1", "f2")} for b in books})
    x = pd.concat({k: out["I5", k, "next_close"]["net"].loc["1987-10-01":"1987-10-31"] for k in ("plain", "a1", "b1")}, axis=1)
    print("October 1987, I5:", ((1 + x).prod() - 1).round(3).to_dict())


if __name__ == "__main__":
    rebuild()
    counts()
    pooled()
    losses()
