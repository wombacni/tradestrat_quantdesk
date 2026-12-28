"""Doubts about D2 and Z, asked after the result was seen: they can weaken a
figure and not make one."""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import recompute as rc

FAMILIES = ("flag", "other triangles", "rectangle", "symmetrical triangle")
CLASSES = ("large", "middle", "small")


# ---------------------------------------------------------------------------------------------- D2
def probe_d2() -> None:
    p, o, e, d, q, near = rc.load_all()
    k = rc.cell(e, "D2")
    fam = e["name"].map(rc.FAMILY)
    e, d = e.assign(fam=fam), d.assign(fam=d["name"].map(rc.FAMILY))
    n = e.loc[k, "week"].value_counts()
    monday = pd.Series(p.days).groupby(p.week).min().dt.strftime("%Y-%m-%d")
    y = (e["y"] - e["u"]).to_numpy()
    print(
        "busiest weeks:",
        [
            (monday[w], int(c), round(100 * float(y[k & (e["week"] == w)].mean()), 1))
            for w, c in n[:8].items()
        ],
    )
    top = list(n.index)
    w = rc.week_weight(e["week"].to_numpy(), k)
    part = pd.Series(np.bincount(e["week"], w * np.nan_to_num(y)) / w.sum())
    lead = list(part.sort_values(ascending=False).index)
    print(
        f"weeks {len(n)}; the three busiest hold {n[:3].sum() / k.sum():.3f} of the cases and "
        f"{w[e['week'].isin(top[:3])].sum() / w.sum():.3f} of the weight; "
        f"coins {e.loc[k, 'i'].nunique()}"
    )
    cuts = {"all": lambda f: np.ones(len(f), bool)}
    for m in (1, 3, 5, 10):
        cuts[f"without the {m} busiest weeks"] = lambda f, m=m: ~f["week"].isin(top[:m]).to_numpy()
    for m in (3, 5, 10):
        cuts[f"without the {m} weeks that help most"] = lambda f, m=m: (
            ~f["week"].isin(lead[:m]).to_numpy()
        )
    for y_ in range(2020, 2025):
        cuts[str(y_)] = lambda f, y_=y_: (f["year"] == y_).to_numpy()
    for y_ in range(2020, 2025):
        cuts[f"without {y_}"] = lambda f, y_=y_: (f["year"] != y_).to_numpy()
    for g, c in enumerate(CLASSES):
        cuts[c] = lambda f, g=g: (f["cls"] == g).to_numpy()
    for c in FAMILIES:
        cuts[c] = lambda f, c=c: (f["fam"] == c).to_numpy()
        cuts[f"without {c}"] = lambda f, c=c: (f["fam"] != c).to_numpy()
    rows = []
    for name, cut in cuts.items():
        arms, m, md = rc.against(e, d, q, near, "D2", cut)
        r = {
            "cut": name,
            "cases": m,
            "weeks": e.loc[k & cut(e), "week"].nunique(),
            "dealt cases": md,
        }
        for what, a in arms.items():
            j = rc.judge(a)
            r |= {
                what: j["value"],
                f"{what}: error": j["error, weeks"],
                f"{what}: p": j["p, weeks"],
            }
        rows.append(r)
    for name in ("up", "D2"):  # without the fitted line; the mirror image
        for line in (True, False):
            arms, m, md = rc.against(e, d, q, near, name, line=line)
            r = {
                "cut": f"{'after a rise' if name == 'up' else 'after a fall'}, "
                f"{'with' if line else 'without'} the fitted line",
                "cases": m,
                "dealt cases": md,
            }
            for what, a in arms.items():
                j = rc.judge(a)
                r |= {
                    what: j["value"],
                    f"{what}: error": j["error, weeks"],
                    f"{what}: p": j["p, weeks"],
                }
            rows.append(r)
    rc.write(pd.DataFrame(rows), "d2_probes")

    # raw shares, and against all bars of all coins of the same week (known only afterwards)
    f = o["first"][-1]
    ok = p.use & np.isfinite(f)
    up = np.bincount(p.week, np.where(ok, f, 0).sum(1)) / np.maximum(
        np.bincount(p.week, ok.sum(1)), 1
    )
    r = []
    for name in ("D2", "up"):
        c = rc.cell(e, name)
        week = e["week"].to_numpy()
        ww = rc.week_weight(week, c)
        same = np.where(e["way"] > 0, up[week], 1 - up[week])
        own = np.flatnonzero(rc.cell(e, "D1"))
        pq = q["y"].to_numpy()[near[0]].mean(axis=1)
        qs = c[own]
        qweek, qway = q["week"].to_numpy(), q["way"].to_numpy()
        qsame = np.where(qway > 0, up[qweek], 1 - up[qweek])[near[0]].mean(axis=1)
        a = {
            "case": name,
            "cases": int(c.sum()),
            "share, plain": e.loc[c, "y"].mean(),
            "share, by week": ww @ e["y"] / ww.sum(),
            "usual": ww @ e["u"] / ww.sum(),
            "pauses": ww[own][qs] @ pq[qs] / ww.sum(),
            "same week, all coins": ww @ same / ww.sum(),
            "week of the pauses, all coins": ww[own][qs] @ qsame[qs] / ww.sum(),
        }
        j = rc.judge([(1, *rc.sums(e["y"].to_numpy() - same, week, ww, int(week.max()) + 1))])
        a |= {"over the same week": j["value"], "error": j["error, weeks"], "p": j["p, weeks"]}
        r.append(a)
    print(pd.DataFrame(r).T.to_string())

    # what had been seen before the freeze: the same cases?
    from quantdesk import store

    old = pd.read_parquet(
        store.root() / "nl_results/crypto_engine2/marks1/direction/events_h4_real.parquet"
    )
    print("old table:", len(old), "rows; last year", old["year"].max())
    x = old[old["name"].isin(list(rc.FAMILY)) & (old["way"] < 0) & np.isfinite(old["first"])]
    x = x[(x["size"] >= rc.STRONG) & (x["loud"] >= rc.LOUD)]
    mine = e[k]
    who = near[0][k[np.flatnonzero(rc.cell(e, "D1"))]]
    print(
        f"every case alike, not capped by week: cases {e.loc[k, 'y'].mean():.4f}, their pauses "
        f"{q['y'].to_numpy()[who].mean():.4f}"
    )
    # two tables with their own numbering of bars and coins: matched by name, year,
    # length, size and volume of the impulse
    key = ["name", "n", "year"]
    m1 = mine.assign(a=mine["size"].round(5), b=mine["loud"].round(4))
    m2 = x.assign(a=x["size"].round(5), b=x["loud"].round(4))
    both = m1.merge(m2, on=[*key, "a", "b"], how="inner", suffixes=("", "_old"))
    print("cases matched more than once:", int(both.duplicated(["i", "row"]).sum()))
    print(
        f"old cases {len(x)}, of the run {len(mine)}, the same {len(both)}; outcomes that differ "
        f"{(both['first'] != both['first_old']).sum()}; old share "
        f"{1 - x['first'].mean():.4f}, new plain {1 - mine['first'].mean():.4f}"
    )


# ----------------------------------------------------------------------------------------------- Z
def controls(t):
    """Distance, time to the touch, close of the touch bar, trend, place in the range."""
    return {
        "distance": pd.cut(t["away"], [0, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 7]),
        "bars to the touch": pd.cut(t["bars"], [-1, 0, 1, 2, 4, 7, 11, 20]),
        "close of the touch bar": pd.cut(t["close"], [-99, -1, -0.5, -0.25, 0, 0.25, 0.5, 1, 99]),
        "trend": pd.cut(t["trend"], [-99, -1.5, -0.75, -0.25, 0.25, 0.75, 1.5, 99]),
        "outside the range": pd.cut(t["outside"], [-99, -4, -2, -1, -0.5, -0.01, 0.5, 1, 2, 99]),
    }


def alike(t, keys):
    """The random levels weighed so that they are spread over the cells as the strong zones are."""
    c = t.groupby(keys, observed=True).ngroup().fillna(-1).to_numpy(int)
    real, ok = t["real"].to_numpy(bool), np.isfinite(t["held"].to_numpy()) & (c >= 0)
    week, v, weeks = t["week"].to_numpy(), t["held"].to_numpy(), int(t["week"].max()) + 1
    w = np.where(real, rc.week_weight(week, real & ok), rc.week_weight(week, ~real & ok))
    a, b = (np.bincount(c[m], w[m], c.max() + 1) for m in (real & ok, ~real & ok))
    both = (a > 0) & (b > 0)
    w = np.where(ok & both[c], w, 0) * np.where(real, 1, (a / np.maximum(b, 1e-12))[c])
    return [(s, *rc.sums(v, week, w * m, weeks)) for s, m in ((1, real), (-1, ~real))]


def probe_zones() -> None:
    p = rc.bars()
    t = rc.zone_outcomes(p, rc.cases("touches"))
    t = t[np.isfinite(t["held"])].reset_index(drop=True)
    rows = []

    def add(what, k=None, arms=None):
        a = arms or rc.zone_gap(t, k)
        j = rc.judge(a)
        m = [x.sum() / w.sum() for _, x, w in a]
        kk = np.ones(len(t), bool) if k is None else np.asarray(k)
        rows.append(
            {
                "cut": what,
                "zones": int((kk & t["real"]).sum()),
                "levels": int((kk & ~t["real"]).sum()),
                "zones hold": m[0],
                "levels hold": m[1],
                "gap": j["value"],
                "error": j["error, weeks"],
            }
        )

    add("all")
    for y in range(2020, 2025):
        add(str(y), t["year"] == y)
    for g, c in enumerate(CLASSES):
        add(c, t["cls"] == g)
    add("resistance above", t["side"] > 0)
    add("support below", t["side"] < 0)
    s = t["strength"].fillna(0)
    lo, hi = np.quantile(s[t["real"]], [1 / 3, 2 / 3])
    for what, k in (
        ("weakest third of the strong zones", s <= lo),
        ("middle third", (s > lo) & (s <= hi)),
        ("strongest third", s > hi),
    ):
        add(what, ~t["real"] | k)
    c = controls(t)
    for name, x in c.items():
        add(f"levels weighed to the same {name}", arms=alike(t.assign(x=x), ["x"]))
    t = t.assign(**{f"c{k}": x for k, x in enumerate(c.values())})
    add("the same distance and time to the touch", arms=alike(t, ["c0", "c1", "side"]))
    add(
        "the same distance, time, close of the touch bar", arms=alike(t, ["c0", "c1", "c2", "side"])
    )
    add("the same time, close, place in the range", arms=alike(t, ["c1", "c2", "c4", "side"]))
    add("the same trend, close, place in the range", arms=alike(t, ["c2", "c3", "c4", "side"]))
    # not asked: zones against levels of the same moment. That keeps only moments in which both were
    # reached, which is known afterwards and picks the moves that went through.
    add("level inside the last 250 bars' range", t["outside"] < -0.01)
    add("level at their very edge (within half a range)", t["outside"].abs() <= 0.5)
    add("away from the edge, inside", t["outside"] < -0.5)
    add("beyond the range by more than half a range", t["outside"] > 0.5)
    rc.write(pd.DataFrame(rows), "zones_probes")
    m = t.groupby("real")[["away", "bars", "close", "trend", "outside"]].mean()
    print(m.to_string())
    print(
        t.groupby("real")["outside"]
        .apply(
            lambda x: pd.Series(
                {
                    "edge": (x.abs() <= 0.5).mean(),
                    "beyond": (x > 0.5).mean(),
                    "inside": (x < -0.5).mean(),
                }
            )
        )
        .to_string()
    )
    print(
        t.groupby(["real", "c2"], observed=True)["held"]
        .agg(["size", "mean"])
        .unstack(0)
        .to_string()
    )
    print(
        t.groupby(["real", "c4"], observed=True)["held"]
        .agg(["size", "mean"])
        .unstack(0)
        .to_string()
    )


def _zones_of(job):
    i, a, tape, use, year, draw = job
    r = rc.seeing.Reader(
        rc.seeing.dealt_tape(tape, np.random.default_rng([99, i, a, draw])),
        use,
        [98, i, a, draw],
        None,
        gauge=False,
    )
    with np.errstate(all="ignore"):
        r.zones()
        got = r.finish(year)[2]
    return [(i, a + g["t"], g["real"], g["turned"], draw) for g in got]


def dealt_zones() -> None:
    """The finder of zones and random levels on the coins' own bars dealt again: what the
    placing alone gives."""
    p = rc.bars()
    jobs = [
        (i, a, p.tape(i, a, b), p.use[a:b, i], p.year[a:b], d)
        for i, a, b in p.pieces()
        for d in (0, 1)
    ]
    with ProcessPoolExecutor(4) as pool:
        got = [r for x in pool.map(_zones_of, jobs, chunksize=4) for r in x]
    f = pd.DataFrame(got, columns=["i", "row", "real", "held", "draw"])
    f["week"], f["year"], f["real"] = p.week[f["row"]], p.year[f["row"]], f["real"].astype(bool)
    rows = []
    for what, k in (
        ("both draws", f["draw"] >= 0),
        ("draw 1", f["draw"] == 0),
        ("draw 2", f["draw"] == 1),
        *((str(y), f["year"] == y) for y in range(2020, 2025)),
    ):
        a = rc.zone_gap(f, k)
        j = rc.judge(a)
        ok = k & np.isfinite(f["held"])
        rows.append(
            {
                "cut": what,
                "zones": int((ok & f["real"]).sum()),
                "levels": int((ok & ~f["real"]).sum()),
                "zones hold": a[0][1].sum() / a[0][2].sum(),
                "levels hold": a[1][1].sum() / a[1][2].sum(),
                "gap": j["value"],
                "error": j["error, weeks"],
            }
        )
    rc.write(pd.DataFrame(rows), "zones_dealt")
