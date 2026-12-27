# ruff: noqa: E501
"""Luck in US23 c: trading day, quarterly months, neighbouring settings, random picks, number of names, delistings.
The spread around the headline is the result; nothing is chosen from it."""

import itertools
import warnings

import numpy as np
import pandas as pd
from us23_compare_lib import his, scores
from us23_scrutiny import month, ols
from v2_core import OUT, Panel, line, pick, run

warnings.filterwarnings("ignore")
P = {t: Panel(t) for t in "SR"}
base = pd.read_parquet(OUT / "scrutiny.parquet")
B = {t: base[t] for t in ("S", "R", "S+R")}


def show(name, rs, out=None):
    """rs: per set daily returns."""
    r = (rs["S"] + rs["R"]) / 2
    row = [name]
    for t, s in (("S", rs["S"]), ("R", rs["R"]), ("S+R", r)):
        s = s.dropna()
        b = B[t].reindex(s.index)
        m = month(pd.concat([s.rename("x"), b[["ewnf", "pool", "spy", "rf"]]], axis=1))
        a = ols(m["x"] - m["rf"], m[["ewnf"]].sub(m["rf"], axis=0), boot=2)
        row += [line(s)["ret"], (m["x"] - m["ewnf"]).mean() * 12, a[0], a[1]]
    if out is not None:
        out.append(row[1:])
    print(
        f"{row[0]:34s}"
        + " | ".join(
            f"{row[i]:6.1%} ex {row[i + 1]:+5.1%} al {row[i + 2]:+5.1%} t{row[i + 3]:4.1f}"
            for i in (1, 5, 9)
        )
    )


def both(name, out=None, times=1.0, **k):
    show(name, {t: run(P[t], his(P[t], **k), times) for t in "SR"}, out)


print("return, excess on the equal weight of non-financials, alpha to it: S | R | S+R")
both("headline")
print("-- trading day after month end")
o = []
for d in (0, 3, 6, 9, 12, 15, 18):
    both(f"signal {d} sessions later", o, offset=d)
print(
    "   spread S+R return",
    np.round(np.ptp([r[8] for r in o]), 3),
    "excess",
    np.round([r[9] for r in o], 3),
)
print("-- quarterly, by first month")
for f in (0, 1, 2):
    both(f"quarterly from month {f}", every=3, first=f)
print("-- neighbouring settings")
o = []
vols = {}
for t in "SR":
    r = pd.DataFrame(P[t].close).pct_change(fill_method=None)
    vols[t] = {
        60: r.rolling(60, min_periods=50).std().to_numpy(),
        126: r.rolling(126, min_periods=100).std().to_numpy(),
        252: P[t].vol,
    }
for n, h, v, rd in itertools.product((30, 40, 60), (1 / 3, 0.5, 2 / 3), (126, 252), (True, False)):
    show_name = f"n{n} calm {h:.2f} vol{v} rd {rd}"
    show(show_name, {t: run(P[t], his(P[t], n=n, half=h, rd=rd, vol=vols[t][v])) for t in "SR"}, o)
o = np.array(o)
print(
    "36 settings: excess S+R min/median/max",
    np.round(np.percentile(o[:, 9], [0, 50, 100]), 3),
    "alpha",
    np.round(np.percentile(o[:, 10], [0, 50, 100]), 3),
    "excess S",
    np.round(np.percentile(o[:, 1], [0, 50, 100]), 3),
    "R",
    np.round(np.percentile(o[:, 5], [0, 50, 100]), 3),
)
print("-- cost and delisting")
both("double cost", times=2)
q = {t: Panel(t, "strict_v1") for t in "SR"}
show("strict delisting table", {t: run(q[t], his(q[t])) for t in "SR"})
print("-- fewer names in each set (S + R): tracking against the 40-name book")
full = {t: run(P[t], his(P[t])) for t in "SR"}
for n in (20, 10, 5):
    s = {t: run(P[t], his(P[t], n=n), 1) for t in "SR"}
    show(f"best {n} + {n}", s)
    r = (s["S"] + s["R"]) / 2
    print(
        "     tracking error against 40 + 40",
        round((r - (full["S"] + full["R"]) / 2).std() * 252**0.5, 3),
        line(r),
    )
    # a random n of the 40, drawn once per slot: which names one happens to own
    rng = np.random.default_rng(0)
    got = []
    for _ in range(60):
        x = {}
        for t in "SR":
            key = rng.random(len(P[t].names))
            x[t] = run(
                P[t],
                {
                    d: {j: 1 / n for j in sorted(h, key=lambda j: key[j])[:n]}
                    for d, h in his(P[t]).items()
                },
            )
        r = (x["S"] + x["R"]) / 2
        got.append(
            [line(r)["ret"], (r - (full["S"] + full["R"]) / 2).std() * 252**0.5, line(r)["loss"]]
        )
    print(
        f"     any {n} + {n} of the 40: yearly return 5%/50%/95%",
        np.round(np.percentile(np.array(got)[:, 0], [5, 50, 95]), 3),
        "tracking",
        np.mean(got, axis=0)[1].round(3),
        "loss",
        np.mean(got, axis=0)[2].round(2),
    )
print("-- random picks: 40 of the calm pool with the same holding rule")
rng = np.random.default_rng(3)
got = []
for _ in range(200):
    x = {}
    for t in "SR":
        key = rng.random(len(P[t].names))
        bk, held = {}, set()
        for d in P[t].signals:
            y = scores(P[t], d)
            y = y[(y["v"] <= 0.5) & y["q"].notna()]
            # slowly moving random score: same turnover order as the rule
            key = 0.9 * key + 0.1 * rng.random(len(key))
            h = pick(pd.Series(key[y.index], index=y.index), held)
            held = set(h)
            bk[d] = {j: 1 / 40 for j in h}
        x[t] = run(P[t], bk)
    got.append(line((x["S"] + x["R"]) / 2)["ret"])
print(
    "   random S+R return 5/50/95/99/max",
    np.round(np.percentile(got, [5, 50, 95, 99, 100]), 3),
    "share at or above the book",
    np.mean(np.array(got) >= line((full["S"] + full["R"]) / 2)["ret"]),
)
