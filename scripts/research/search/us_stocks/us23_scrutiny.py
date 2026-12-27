# ruff: noqa: E501
"""US23 c taken apart by the second agent. The rule is frozen (the first agent's reading); nothing here
searches for a better one. Every figure is 2017-01 to 2021-12, in-sample."""

import warnings

import numpy as np
import pandas as pd
from us23_compare_lib import calm_only, ew_books, his, prof_only
from v2_core import OUT, Panel, line, nw, run

warnings.filterwarnings("ignore")
P = {}


def month(r):
    return (1 + r).groupby(r.index.to_period("M")).prod() - 1


def ols(y, X, boot=4000, block=6, seed=1):
    """Monthly alpha a year: OLS t, Newey-West(3) t, and a 95% interval from a block bootstrap of months."""
    y = np.asarray(y)
    Z = np.column_stack([np.ones(len(y)), np.asarray(X)])
    b = np.linalg.lstsq(Z, y, rcond=None)[0]
    e = y - Z @ b
    se = np.sqrt(np.diag(np.linalg.inv(Z.T @ Z)) * (e @ e) / (len(y) - Z.shape[1]))
    rng = np.random.default_rng(seed)
    n = len(y)
    out = []
    for _ in range(boot):
        i = (rng.integers(0, n, n // block + 1)[:, None] + np.arange(block)).ravel()[:n] % n
        out.append(np.linalg.lstsq(Z[i], y[i], rcond=None)[0][0])
    lo, hi = np.percentile(out, [2.5, 97.5])
    nwt = nw(y, np.asarray(X), 3)[1]
    return b[0] * 12, b[0] / se[0], nwt, lo * 12, hi * 12, b[1:]


def series(tag):
    p = P.setdefault(tag, Panel(tag))
    d = {
        "book": run(p, his(p)),
        "ew": run(p, ew_books(p, True), 0),
        "ewnf": run(p, ew_books(p, False), 0),
        "calm": run(p, calm_only(p)),
        "prof": run(p, prof_only(p)),
        "neutral": run(p, his(p, neutral=True)),
        "pool": run(p, his(p, pool=True), 0),
    }
    print(tag, "turnover", {k: round(v.attrs["turn"], 2) for k, v in d.items()})
    x = pd.DataFrame(d)
    x["spy"], x["rf"] = p.spy, p.rf
    return x


if __name__ == "__main__":
    data = {t: series(t) for t in ("S", "R", "M", "C")}
    data["S+R"] = (data["S"] + data["R"]) / 2
    pd.concat(data, axis=1).to_parquet(OUT / "scrutiny.parquet")
    for t, x in data.items():
        print("\n==", t)
        for k in ("book", "neutral", "ew", "ewnf", "pool", "calm", "prof", "spy"):
            a = line(x[k])
            ex = month(x[k]) - month(x["rf"])
            print(
                f"  {k:8s} {a['ret']:6.1%} vol {a['vol']:5.1%} loss {a['loss']:5.0%} Sharpe {ex.mean() / ex.std() * 12**0.5:.2f}"
            )
        m = x.apply(month)
        e = m.sub(m["rf"], axis=0)
        for b in ("book", "neutral"):
            for label, cs in (
                ("spy", ["spy"]),
                ("ew", ["ew"]),
                ("ewnf", ["ewnf"]),
                ("pool", ["pool"]),
                ("calm", ["calm"]),
                ("prof", ["prof"]),
                ("ewnf+calm", ["ewnf", "calm"]),
                ("ewnf+calm+prof", ["ewnf", "calm", "prof"]),
            ):
                a, to, tn, lo, hi, be = ols(e[b], e[cs])
                d = m[b] - m[cs[0]]
                dt = d.mean() / d.std() * len(d) ** 0.5
                print(
                    f"  {b:7s} on {label:15s} alpha {a:+.1%} [{lo:+.1%}, {hi:+.1%}] t {to:.1f} (NW3 {tn:.1f}) beta {np.round(be, 2)}"
                    + (
                        f" | plain excess {d.mean() * 12:+.1%} t {dt:.1f} [{(d.mean() - 2 * d.std() / len(d) ** 0.5) * 12:+.1%}, {(d.mean() + 2 * d.std() / len(d) ** 0.5) * 12:+.1%}]"
                        if len(cs) == 1
                        else ""
                    )
                )
        y = (1 + x).groupby(x.index.year).prod() - 1
        print(
            (y[["book", "neutral", "ew", "ewnf", "pool", "calm", "prof", "spy"]] * 100)
            .round(1)
            .to_string()
        )
        no = m[m.index.year != 2020]
        en = no.sub(no["rf"], axis=0)
        a, to, tn, lo, hi, be = ols(en["book"], en[["ewnf"]])
        d = no["book"] - no["ewnf"]
        print(
            f"  without 2020: excess on ewnf {d.mean() * 12:+.1%} t {d.mean() / d.std() * len(d) ** 0.5:.1f}; alpha {a:+.1%} [{lo:+.1%}, {hi:+.1%}] t {to:.1f} beta {be[0]:.2f}"
        )
        no = m[~((m.index >= "2020-02") & (m.index <= "2020-04"))]
        en = no.sub(no["rf"], axis=0)
        a, to, tn, lo, hi, be = ols(en["book"], en[["ewnf"]])
        d = no["book"] - no["ewnf"]
        print(
            f"  without Feb-Apr 2020: excess {d.mean() * 12:+.1%} t {d.mean() / d.std() * len(d) ** 0.5:.1f}; alpha {a:+.1%} [{lo:+.1%}, {hi:+.1%}] t {to:.1f}"
        )
