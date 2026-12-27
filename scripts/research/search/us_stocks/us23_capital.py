# ruff: noqa: E501
"""US23 c: whole shares at small capital, delistings met, timing check, and the first agent's own series on plain errors."""

import warnings

import numpy as np
import pandas as pd
from us23_compare_lib import his
from us23_scrutiny import month, ols
from v2_core import OUT, Panel, run

warnings.filterwarnings("ignore")
P = {t: Panel(t) for t in "SR"}
B = {t: his(P[t]) for t in "SR"}
full = {t: run(P[t], B[t]) for t in "SR"}
z = pd.read_parquet(OUT / "scrutiny.parquet")
for n in (40, 20):
    b = {t: his(P[t], n=n) for t in "SR"}
    ref = sum(run(P[t], b[t]) for t in "SR") / 2
    for cap in (10e3, 25e3, 50e3, 100e3):
        out, idle = [], []
        for t in "SR":
            c, k = {}, []
            for d, h in b[t].items():
                money = cap / 2  # the account kept at its starting size
                c[d] = {
                    j: np.floor(money * w / P[t].price[d, j]) * P[t].price[d, j] / money
                    for j, w in h.items()
                }
                k.append(1 - sum(c[d].values()))
            out.append(run(P[t], c))
            idle.append(np.mean(k))
        r = (out[0] + out[1]) / 2
        print(
            f"{n}+{n} names, {cap:,.0f} dollars, whole shares: left in cash {np.mean(idle):.1%}, tracking {(r - ref).std() * 252**0.5:.2%}, return a year {(r - ref).mean() * 252:+.2%}"
        )
for t in "SR":
    p, met = P[t], []
    for d, h in B[t].items():
        nxt = [s for s in p.signals if s > d]
        stop = nxt[0] + 1 if nxt else len(p.days)
        met += [
            (p.names[j], round(p.ret[p.gone[j], j], 3))
            for j in h
            if d + 1 < p.gone[j] <= min(stop, len(p.days) - 1)
        ]
    print(
        t,
        "holdings that stopped trading while held:",
        len(met),
        "mean last-day return",
        np.mean([m[1] for m in met]).round(3),
        "worst",
        min(m[1] for m in met),
    )
    age = []
    for d in B[t]:
        x = p.at(d).loc[list(B[t][d])]
        lag = (
            p.days[d].tz_localize("America/New_York")
            + pd.Timedelta(hours=16)
            - x["accepted"].dt.tz_convert("America/New_York")
        ).dt.total_seconds() / 86400
        age.append([lag.min(), lag.median(), (p.days[d] - x["period"]).dt.days.median()])
    a = np.array(age)
    print(
        "   days since the filing: least",
        a[:, 0].min().round(2),
        "median",
        np.median(a[:, 1]).round(0),
        "; since the period end, median",
        np.median(a[:, 2]),
    )
f = pd.read_parquet(OUT / "first_agent.parquet").mean(axis=1)
x = pd.DataFrame(
    {"x": f, "ew": z["S+R"]["ew"], "ewnf": z["S+R"]["ewnf"], "rf": z["S+R"]["rf"]}
).dropna()
m = month(x)
e = m.sub(m["rf"], axis=0)
for k in ("ew", "ewnf"):
    a = ols(e["x"], e[[k]])
    d = m["x"] - m[k]
    print(
        "first agent's series on",
        k,
        f"alpha {a[0]:+.1%} [{a[3]:+.1%}, {a[4]:+.1%}] plain t {a[1]:.1f}, Newey-West(3) t {a[2]:.1f}; excess {d.mean() * 12:+.1%} t {d.mean() / d.std() * 60**0.5:.1f}",
    )
rng = np.random.default_rng(0)
print(
    "best of 50 (70) unrelated rules, t: median",
    [round(np.median(rng.standard_normal((20000, k)).max(1)), 2) for k in (50, 70)],
    "95%",
    [round(np.percentile(rng.standard_normal((20000, k)).max(1), 95), 2) for k in (50, 70)],
)
