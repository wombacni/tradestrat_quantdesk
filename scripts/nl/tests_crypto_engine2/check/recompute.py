"""D1, D2, D4 and Z of crypto_engine2 (stage 2) computed again with own code; doubts about D2 and Z.

    export QUANTDESK_STORE=<main checkout>/data/store
    RUN=scripts/nl/tests_crypto_engine2/check/recompute.py
    python $RUN agree    # recompute.csv
    python $RUN d2       # d2_probes.csv
    python $RUN zones    # zones_probes.csv
    python $RUN dealt    # zones_dealt.csv: the zone finder on bars dealt again

**Reused from the run:** the 4-hour bars with eligibility, weeks and classes (``panel.of_world``);
the list of cases the detector found (bar, coin, name, direction, size and volume of the impulse,
length, range, place), of pauses, of dealt cases and of zones and random levels reached; the
dealing of the bars (``seeing.dealt_tape``, same seeds); for ``dealt`` also the zone finder.
**Own:** the usual range, what the price did first, the coin's usual share, whether a level held,
the selection of the cases, the weights of the weeks, the ten nearest pauses and the line, every
estimate, error and p. ``judge2`` is not imported, but it was read: where the plan leaves a choice
open (scaling, clipping, the line), its choice is repeated here.

Nothing after 2024-12-31 is read: ``bars`` refuses it. Written to the results folder, ``recheck/``:
statistics only.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

NL = Path(__file__).resolve().parents[2]
ROOT = NL.parents[1]
sys.path[:0] = [str(NL), str(NL / "data"), str(ROOT)]
from crypto_base import tables  # noqa: E402

from tests_crypto_engine2 import panel, seeing  # noqa: E402

LAST = pd.Timestamp("2025-01-01")  # the bar that ends 2024 carries this stamp
OUT = ROOT / "docs/research/next-level/results/crypto_engine2/recheck"
STRONG, LOUD, WEEK_CAP, NEAREST, DRAWS = 13.36, 1.42, 10, 10, 20000
FAMILY = {
    "symmetrical_triangle": "symmetrical triangle",
    "ascending_triangle": "other triangles",
    "descending_triangle": "other triangles",
    "rectangle": "rectangle",
    "flag": "flag",
    "bear_flag": "flag",
}


# ----------------------------------------------------------------------------- prices and outcomes
def bars() -> panel.Panel4:
    p = panel.of_world(tables.load("2024-12-31", fine=False))
    if p.days.max() > LAST or p.year.max() > 2024:
        raise SystemExit("a bar of the locked years")
    return p


def cases(name: str) -> pd.DataFrame:
    from quantdesk import store

    f = pd.read_parquet(store.root() / "nl_results/crypto_engine2/stage2/run" / f"{name}.parquet")
    if f["year"].max() > 2024:
        raise SystemExit("a case of the locked years")
    return f


def usual_range(h, lo):
    return pd.Series(h - lo).rolling(60).median().shift(1).to_numpy()


def ahead(x, n=20):
    """Row t: the n bars after t. Rows without n bars are left out."""
    return np.lib.stride_tricks.sliding_window_view(x[1:], n)


def when(hit):
    return np.where(hit.any(axis=1), hit.argmax(axis=1), 999)


def rises_first(h, lo, c):
    """1: up two usual ranges before down two, within 20 bars; 0: the other way; 0.5: neither,
    or both in the same bar."""
    u, out = usual_range(h, lo), np.full(len(c), np.nan)
    m = len(c) - 20
    if m <= 0:
        return out
    a = when(ahead(h) >= (c + 2 * u)[:m, None])
    b = when(ahead(lo) <= (c - 2 * u)[:m, None])
    out[:m] = np.where(np.isfinite(u[:m]), np.where(a == b, 0.5, (a < b).astype(float)), np.nan)
    return out


def outcomes(p: panel.Panel4, dealt_for: set) -> dict:
    """{(coin, draw)}: tables of "rises first" and of the coin's usual share; draw -1: real bars."""
    first = {k: np.full(p.use.shape, np.nan) for k in (-1, 0, 1)}
    usual = {k: np.full(p.use.shape, np.nan) for k in (-1, 0, 1)}
    by_coin = np.full(p.use.shape, np.nan)  # plan's words: "of that coin and year"
    for i, a, b in p.pieces():
        t, w = p.tape(i, a, b), slice(a, b)
        for d in (-1, 0, 1):
            if d >= 0 and i not in dealt_for:
                continue
            s = (
                t.s
                if d < 0
                else seeing.dealt_tape(
                    t, np.random.default_rng([seeing.BASE["seed"], i, a, 10 + d])
                ).s
            )
            x = rises_first(s.high, s.low, s.close)
            first[d][w, i] = x
            for y in np.unique(p.year[w]):
                k = (p.year[w] == y) & p.use[w, i] & np.isfinite(x)
                if k.any():
                    usual[d][w, i] = np.where(p.year[w] == y, x[k].mean(), usual[d][w, i])
    for y in range(2020, 2025):
        k = (p.year == y)[:, None] & p.use & np.isfinite(first[-1])
        with np.errstate(all="ignore"):
            by_coin[p.year == y] = np.where(k, first[-1], 0).sum(axis=0) / k.sum(axis=0)
    return {"first": first, "usual": usual, "by_coin": by_coin}


def with_impulse(f, first, usual):
    """The case list with own outcomes, turned into the impulse's direction."""
    t, i, up = f["row"].to_numpy(), f["i"].to_numpy(), f["way"].to_numpy() > 0
    x, u = first[t, i], usual[t, i]
    f = f.assign(own_first=x, own_usual=u, y=np.where(up, x, 1 - x), u=np.where(up, u, 1 - u))
    return f[np.isfinite(x) & (f["size"] > 0) & (f["loud"] > 0)].reset_index(drop=True)


def four(f):
    return (f["name"].isin(list(FAMILY)) & (f["size"] >= STRONG) & (f["loud"] >= LOUD)).to_numpy()


def cell(f, name):
    k = four(f)
    if name in ("D2", "D4"):
        k = k & (f["way"] < 0).to_numpy()
    if name == "up":
        k = k & (f["way"] > 0).to_numpy()
    if name in ("D3", "D4"):
        k = k & (f["name"] == "symmetrical_triangle").to_numpy()
    return k


# -------------------------------------------------------------------------------------- the pauses
def nearest(p, e, q):
    """Ten nearest pauses of the strong, loud cases ``e``, and the figures they agree in."""
    span = p.logs["high"] - p.logs["low"]
    unit = pd.DataFrame(span).rolling(60).median().shift(1).to_numpy()
    c = p.logs["close"]

    def x(f):
        t, i, way = (f[k].to_numpy(int) for k in ("row", "i", "way"))
        moves = [
            np.nan_to_num(way * (c[t, i] - c[np.maximum(t - h, 0), i]) / unit[t, i] / h**0.5)
            for h in (10, 30, 60)
        ]
        return np.column_stack(
            [
                *(np.log(np.maximum(f[k], 1e-3)) for k in ("size", "loud", "n", "range")),
                f["back"],
                *moves,
            ]
        )

    a, b = x(e), x(q)
    lo, hi = np.percentile(a, 1, axis=0), np.percentile(a, 99, axis=0)
    a, b = np.clip(a, lo, hi), np.clip(b, lo - 1, hi + 1)
    sd = a.std(axis=0)
    a, b, who = a / sd, b / sd, np.zeros((len(e), NEAREST), int)
    for k, (way, year) in enumerate(zip(e["way"], e["year"], strict=True)):
        there = np.flatnonzero((q["way"] == way) & (q["year"] == year))
        who[k] = there[np.argsort(((b[there] - a[k]) ** 2).sum(axis=1), kind="stable")[:NEAREST]]
    return who, a, b


# ----------------------------------------------------------------------------- weeks, errors and p
def week_weight(week, k):
    n = np.bincount(week[k], minlength=week.max() + 1)
    return np.where(k, np.minimum(n, WEEK_CAP)[week] / np.maximum(n[week], 1), 0.0)


def sums(y, week, w, weeks):
    ok = np.isfinite(y) & (w > 0)
    return (np.bincount(week[ok], w[ok] * y[ok], weeks), np.bincount(week[ok], w[ok], weeks))


def judge(arms, seed=7):
    """``arms``: [(sign, sums, weights)] by week. Weeks drawn anew (single, and in runs of four),
    every mean formed again in each draw; and the sign of whole weeks flipped. One-sided p for
    "above zero"."""
    value = sum(s * a.sum() / b.sum() for s, a, b in arms)
    rng, weeks, out = np.random.default_rng(seed), len(arms[0][1]), {"value": value}
    live = np.flatnonzero(sum(b for _, _, b in arms) > 0)
    for name, run in (("weeks", 1), ("runs of four weeks", 4)):
        got = np.empty(DRAWS)
        for lo in range(0, DRAWS, 1000):
            if run == 1:
                at = live[rng.integers(0, len(live), (1000, len(live)))]
            else:
                start = rng.integers(0, weeks, (1000, weeks // run + 1))
                at = ((start[:, :, None] + np.arange(run)) % weeks).reshape(1000, -1)
            with np.errstate(all="ignore"):
                got[lo : lo + 1000] = sum(s * a[at].sum(1) / b[at].sum(1) for s, a, b in arms)
        got = got[np.isfinite(got)]
        out |= {f"error, {name}": got.std(), f"p, {name}": float((got - value >= value).mean())}
    level = (
        arms[-1][1].sum() / arms[-1][2].sum() if len(arms) > 1 else 0.0
    )  # both arms from one level
    part = sum(s * (a - level * b) / b.sum() for s, a, b in arms)
    flips = rng.choice([-1.0, 1.0], (DRAWS, weeks)) @ part
    out["p, weeks flipped"] = float((flips >= value).mean())
    return out


def against(e, d, q, near, name, keep=None, line=True):
    """The three comparisons of D1 to D4 as lists of arms. ``keep``: a filter on cases, by table."""
    weeks = int(max(f["week"].max() for f in (e, d, q))) + 1
    keep = keep or (lambda f: np.ones(len(f), bool))
    k, kd = cell(e, name) & keep(e), cell(d, name) & keep(d)
    we, wd = week_weight(e["week"].to_numpy(), k), week_weight(d["week"].to_numpy(), kd)
    real = sums((e["y"] - e["u"]).to_numpy(), e["week"].to_numpy(), we, weeks)
    dealt = sums((d["y"] - d["u"]).to_numpy(), d["week"].to_numpy(), wd, weeks)
    who, a, b = near  # rows of the D1 cases, in their order
    own = np.flatnonzero(cell(e, "D1"))
    sub = k[own]
    y, z = e["y"].to_numpy()[own].copy(), q["y"].to_numpy()
    if line:
        used = np.unique(who)
        beta = np.linalg.lstsq(np.c_[np.ones(len(used)), b[used]], z[used], rcond=None)[0][1:]
        y -= (a - b[who].mean(axis=1)) @ beta
    w = we[own]
    served = np.bincount(who[sub].ravel(), np.repeat(w[sub] / NEAREST, NEAREST), len(q))
    return (
        {
            "usual": [(1, *real)],
            "dealt": [(1, *real), (-1, *dealt)],
            "pause": [
                (1, *sums(y, e["week"].to_numpy()[own], w * sub, weeks)),
                (-1, *sums(z, q["week"].to_numpy(), served, weeks)),
            ],
        },
        int(k.sum()),
        int(kd.sum()),
    )


def load_all():
    p = bars()
    e, d, q = cases("events"), cases("dealt"), cases("pauses")
    o = outcomes(p, set(d["i"]))
    e2 = with_impulse(e, o["first"][-1], o["usual"][-1])
    q2 = with_impulse(q, o["first"][-1], o["usual"][-1])
    d2 = pd.concat(
        [with_impulse(d[d["draw"] == k], o["first"][k], o["usual"][k]) for k in (0, 1)],
        ignore_index=True,
    )
    off = {"events": (e2, e), "pauses": (q2, q), "dealt": (d2, d)}
    for name, (own, run) in off.items():
        same_first = np.abs(own["own_first"] - own["first"]).max()
        same_usual = np.abs(own["own_usual"] - own["base"]).max()
        print(
            f"{name}: {len(run)} cases, {len(own)} with an outcome; largest difference to the run: "
            f"first {same_first:.1e}, usual {same_usual:.1e}"
        )
    near = nearest(p, e2[four(e2)].reset_index(drop=True), q2)
    return p, o, e2, d2, q2, near


# ------------------------------------------------------------------------------------------- zones
def zone_outcomes(p, t):
    """Every touch with its own level, touch bar and outcome, and where the level lay."""
    rows = []
    where = {}
    for i, a, b in p.pieces():
        where.setdefault(i, []).append((a, b))
    for i, f in t.groupby("i"):
        for a, b in where[i]:
            g = f[(f["row"] >= a) & (f["row"] < b)]
            if not len(g):
                continue
            h, lo, c = (p.logs[k][a:b, i].astype(float) for k in ("high", "low", "close"))
            u = usual_range(h, lo)
            top = pd.Series(h).rolling(250, min_periods=1).max().to_numpy()
            low = pd.Series(lo).rolling(250, min_periods=1).min().to_numpy()
            now, side, away = g["row"].to_numpy() - a, g["side"].to_numpy(), g["away"].to_numpy()
            r = u[now - 1]
            level = c[now - 1] + side * away * r
            hx, lx = np.r_[h, np.full(45, np.nan)], np.r_[lo, np.full(45, np.nan)]
            ahead_ = now[:, None] + np.arange(20)
            with np.errstate(invalid="ignore"):
                reach = np.where(
                    side[:, None] > 0,
                    hx[ahead_] >= (level - 0.25 * r)[:, None],
                    lx[ahead_] <= (level + 0.25 * r)[:, None],
                )
                bar = now + when(reach)
                after = bar[:, None] + 1 + np.arange(20)
                up = when(hx[after] >= (level + 1.5 * r)[:, None])
                down = when(lx[after] <= (level - 1.5 * r)[:, None])
            back, beyond = np.where(side > 0, down, up), np.where(side > 0, up, down)
            held = np.where(back == beyond, 0.5, (back < beyond).astype(float))
            held = np.where(bar + 20 < len(h), held, np.nan)
            rows.append(
                pd.DataFrame(
                    {
                        "own_bar": bar + a,
                        "held": held,
                        "bars": bar - now,
                        "close": side
                        * (c[bar] - level)
                        / r,  # close of the touch bar beyond the level, u
                        "outside": np.where(side > 0, level - top[now - 1], low[now - 1] - level)
                        / r,
                        "trend": side * (c[now - 1] - c[np.maximum(now - 31, 0)]) / (r * 30**0.5),
                    },
                    index=g.index,
                )
            )
    return t.join(pd.concat(rows))


def zone_gap(t, k=None, y="held"):
    k = np.ones(len(t), bool) if k is None else np.asarray(k)
    week, real, v = t["week"].to_numpy(), t["real"].to_numpy(bool), t[y].to_numpy()
    ok = k & np.isfinite(v)
    weeks = int(t["week"].max()) + 1
    return [
        (s, *sums(v, week, week_weight(week, ok & m), weeks)) for s, m in ((1, real), (-1, ~real))
    ]


def level_mean(t, k):
    a = zone_gap(t, k)
    return [x.sum() / w.sum() if w.sum() else np.nan for _, x, w in a]


def write(f, name):
    OUT.mkdir(parents=True, exist_ok=True)
    f.to_csv(OUT / f"{name}.csv", index=False, float_format="%.6g")
    pd.set_option("display.width", 220, "display.max_columns", 40, "display.max_rows", 200)
    print(f.to_string())


# ------------------------------------------------------------------------------------------ stages
def agree():
    run = pd.read_csv(OUT.parent / "tests.csv").set_index("test")
    p, o, e, d, q, near = load_all()
    rows = []
    for name in ("D1", "D2", "D4"):
        arms, n, nd = against(e, d, q, near, name)
        for what, a in arms.items():
            j = judge(a)
            rows.append(
                {
                    "test": name,
                    "against": what,
                    "cases, run": run.at[name, "cases"],
                    "cases": n,
                    "dealt cases": nd if what == "dealt" else np.nan,
                    "run": run.at[name, f"{what}: gap"],
                    "own": j.pop("value"),
                    "error, run": run.at[name, f"{what}: error"],
                    "p, run": run.at[name, f"{what}: p"],
                }
                | j
            )
    t = zone_outcomes(p, cases("touches"))
    print(
        "touch bars that differ:",
        int((t["own_bar"] != t["bar"]).sum()),
        "; outcomes that differ:",
        int((t["held"].fillna(9) != t["turned"].fillna(9)).sum()),
        "of",
        len(t),
    )
    j = judge(zone_gap(t))
    ok = np.isfinite(t["held"])
    rows.append(
        {
            "test": "Z",
            "against": "random",
            "cases, run": run.at["Z", "cases"],
            "cases": int((ok & t["real"]).sum()),
            "run": run.at["Z", "random: gap"],
            "own": j.pop("value"),
            "error, run": run.at["Z", "random: error"],
            "p, run": run.at["Z", "random: p"],
        }
        | j
    )
    f = pd.DataFrame(rows)
    f.insert(7, "difference", f["own"] - f["run"])
    write(f, "recompute")
    # the coin's usual share by coin and year, as the plan words it, not by unbroken stretch
    k = cell(e, "D2")
    b = o["by_coin"][e["row"], e["i"]]
    b = np.where(e["way"] > 0, b, 1 - b)
    w = week_weight(e["week"].to_numpy(), k)
    print(
        "D2 over the usual share by coin and year:", float(w @ np.nan_to_num(e["y"] - b) / w.sum())
    )


if __name__ == "__main__":
    from probes import dealt_zones, probe_d2, probe_zones

    {"agree": agree, "d2": probe_d2, "zones": probe_zones, "dealt": dealt_zones}[sys.argv[1]]()
