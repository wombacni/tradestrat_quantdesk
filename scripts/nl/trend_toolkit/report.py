# ruff: noqa: E501
"""Turns the runs of compare.py into the tables of RESULTS.md and applies the rule of PROTOCOL.md, section 4.

    python scripts/nl/trend_toolkit/report.py      # writes tables/*.csv and trials.csv beside this file, prints the readings
"""

from __future__ import annotations

import csv
import pickle
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from trend_toolkit import SETTINGS, names  # noqa: E402
from trend_toolkit.compare import OUT, window  # noqa: E402
from trend_toolkit.data import EUROPE  # noqa: E402
from trend_toolkit.registry import needs  # noqa: E402

BOUNDS = {"small": 1.5, "exits": 2.0, "lead": -1.0}
TIE = 0.03
DRAWS = 20000
CLOSES = [n for n in names() if needs(n) == "close"]
TABLES = HERE / "tables"


def load(tag):
    with (OUT / f"{tag}.pkl").open("rb") as f:
        r = pickle.load(f)
    r["rows"] = r["rows"][r["rows"].market != "Bitcoin"]
    r["falls"] = r["falls"][r["falls"].market != "Bitcoin"].assign(w=lambda x: window(x.low), score=lambda x: (x.avoided + x.out) / 2)
    r["agg"] = r["agg"][r["agg"].market != "Bitcoin"]
    return r


def keep(r, markets=None, drop_w=None, periods=None):
    """The same results for a part of the markets, windows or years."""
    out = dict(r)
    for k in ("falls", "agg"):
        x = r[k]
        if markets is not None:
            x = x[x.market.isin(markets)]
        if drop_w is not None:
            x = x[~x.w.isin(drop_w)]
        if periods is not None:
            x = x[x.p.isin(periods)] if k == "agg" else x[(x.low.dt.year >= 2010) if periods == ["2010-21"] else x.low.notna()]
        out[k] = x
    return out


def by_window(r, tools, deep=0.20):
    """Per tool and window: score of the falls, and the sums behind the yearly figures."""
    f = r["falls"]
    f = f[(f.depth >= deep) & f.tool.isin(tools)]
    s = {k: f.pivot_table(index="w", columns="tool", values=k, aggfunc="mean").reindex(columns=tools) for k in ("score", "avoided", "out")}
    a = r["agg"][r["agg"].tool.isin(tools)].groupby(["w", "tool"])[["gain", "lead", "n", "small", "false", "exits"]].sum().unstack("tool")
    return s, {k: a[k].reindex(columns=tools) for k in ("gain", "lead", "n", "small", "false", "exits")}


def rates(a, w=None):
    """Yearly figures: gain and lead in points a year, costs in points a year, exits a year. w: weights of the windows."""
    m = {k: (v.to_numpy() if w is None else w @ v.to_numpy()) for k, v in a.items()}
    if w is None:
        m = {k: v.sum(0) for k, v in m.items()}
    y = m["n"] / 252
    return {"gain": m["gain"] / m["n"] * 25200, "lead": m["lead"] / m["n"] * 25200, "small": m["small"] / y * 100, "false": m["false"] / y * 100, "exits": m["exits"] / y}


def choose(score, x, k=1.0):
    """Index of the chosen tool, or -1. k scales all three bounds."""
    ok = (x["small"] <= BOUNDS["small"] * k) & (x["exits"] <= BOUNDS["exits"] * k) & (x["lead"] >= BOUNDS["lead"] * k)
    if not ok.any():
        return -1, ok
    s = np.where(ok, score, -np.inf)
    tie = s >= s.max() - TIE
    return int(np.argmax(np.where(tie, x["gain"], -np.inf))), ok


def pick(r, tools=CLOSES, k=1.0, deep=0.20):
    s, a = by_window(r, tools, deep)
    x, score = rates(a), s["score"].mean().to_numpy()
    i, ok = choose(score, x, k)
    doubled = i < 0
    if doubled:
        i, ok = choose(score, x, 2 * k)
    return (tools[i] if i >= 0 else "none (present filter stays)"), doubled, [t for t, o in zip(tools, ok, strict=True) if o]


def interval(num, den, rng, base=None):
    """Mean of windows (den None) or ratio of sums, with a 95% window bootstrap and a max-t band over the columns."""
    num = np.asarray(num, float)
    n = len(num)
    k = rng.integers(0, n, (DRAWS, n))
    count = np.zeros((DRAWS, n))
    np.add.at(count, (np.arange(DRAWS)[:, None], k), 1)
    den = np.ones_like(num) if den is None else np.asarray(den, float)
    est = num.sum(0) / den.sum(0)
    b = (count @ num) / (count @ den)
    sd = b.std(0) + 1e-12
    lo, hi = np.quantile(b, [0.025, 0.975], axis=0)
    c = np.quantile(np.abs((b - est) / sd)[:, sd > 1e-9].max(1), 0.95)
    return pd.DataFrame({"est": est, "lo": lo, "hi": hi, "sim_lo": est - c * sd, "sim_hi": est + c * sd})


def table(r):
    """One row per tool: everything the reader needs, all markets pooled as the protocol says."""
    rows, f = r["rows"], r["falls"]
    out = []
    for t in rows.tool.unique():
        x, y = rows[rows.tool == t], f[f.tool == t]
        yrs = x.years.sum()
        big, fast, slow = y[y.depth >= 0.2], y[(y.depth >= 0.15) & y.fast], y[(y.depth >= 0.15) & ~y.fast]
        w = lambda z, c: z.groupby("w")[c].mean().mean()  # noqa: E731
        n = x.n_exits.sum()
        ups = big.dropna(subset=["up"])
        out.append({
            "tool": t, "markets": len(x), "score": w(big, "score"), "avoided": w(big, "avoided"), "out": w(big, "out"),
            "avoided_30": w(y[y.depth >= 0.3], "avoided"), "fast": w(fast, "avoided"), "slow": w(slow, "avoided"),
            "fast_const": w(fast, "const_avoided"), "slow_const": w(slow, "const_avoided"), "avoided_const": w(big, "const_avoided"),
            "exit_fast": w(fast, "exit_loss"), "exit_slow": w(slow, "exit_loss"), "entry_fast": w(fast, "entry_gain"), "entry_slow": w(slow, "entry_gain"),
            "depth_fast": w(fast, "depth"), "depth_slow": w(slow, "depth"),
            "saved_log": w(big, "saved_log"), "missed_log": w(ups, "missed_log"), "up_log": w(ups, "up"), "saved_const": w(big, "saved_const"),
            "exits": n / yrs, "right": x.right.sum() / n, "late": x.late.sum() / n, "false": x["false"].sum() / n, "small_gain": x.small_gain.sum() / n,
            "false_mean": x.sum_false.sum() / max(x.n_false.sum(), 1e-9), "false_cost": x.sum_false.sum() / yrs,
            "cost_small": (x.cost_small * x.years).sum() / yrs, "cost_ten": (x.cost_ten * x.years).sum() / yrs, "cost_15": (x.cost_fifteen * x.years).sum() / yrs, "cost_large": (x.cost_large * x.years).sum() / yrs,
            "exits_small": (x.exits_small * x.years).sum() / yrs, "sold_five": x.sold_five.sum() / x.n_five.sum(), "sold_ten": x.sold_ten.sum() / x.n_ten.sum(),
            "gain": (x.gain * x.years).sum() / yrs, "gain2": (x.gain2 * x.years).sum() / yrs, "lead": (x.lead * x.years).sum() / yrs, "avg": (x.avg * x.years).sum() / yrs,
            "cagr": x.cagr.mean(), "held": x.held_cagr.mean(), "const": x.const_cagr.mean(), "vol": x.vol.mean(), "mdd": x.mdd.mean(), "held_mdd": x.held_mdd.mean(), "const_mdd": x.const_mdd.mean(),
            "days": (x.days_traded * x.years).sum() / yrs, "under": x.under.median(), "owner": int(x.owner.sum()),
            "loss_ok": int((x.mdd >= x.held_mdd * 2 / 3).sum()), "growth_ok": int((x.cagr >= x.held_cagr).sum()),
        })  # fmt: skip
    return pd.DataFrame(out).set_index("tool")


def log_trials(tab, note, sets):
    p = HERE / "trials.csv"
    new = not p.exists()
    with p.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["idea", "variant", "book", "period", "figure", "date"])
        for t, x in tab.iterrows():
            w.writerow(["tt_" + str(t), note, sets, "to 2021-12-31", f"score {x.score:.3f}, gain {x.gain:.2f}, lead {x.lead:.2f}, exits {x.exits:.2f}, false cost {x.false_cost:.2f}", date.today()])


def intervals(r, tools=CLOSES, base="present", seed=28):
    """Each tool alone, and paired against the present filter, with 95% window intervals and the max-t band."""
    rng = np.random.default_rng(seed)
    s, a = by_window(r, tools)
    f = r["falls"][r["falls"].tool.isin(tools)]
    part = {k: f[(f.depth >= 0.15) & (f.fast == v)].pivot_table(index="w", columns="tool", values="avoided", aggfunc="mean").reindex(columns=tools) for k, v in (("fast", True), ("slow", False))}
    net = f[f.depth >= 0.2].assign(x=lambda z: z.avoided - z.const_avoided).pivot_table(index="w", columns="tool", values="x", aggfunc="mean").reindex(columns=tools)
    j, out = tools.index(base), []
    for name, x, den, unit in (("score", s["score"], None, 1), ("avoided", s["avoided"], None, 1), ("fast", part["fast"], None, 1), ("slow", part["slow"], None, 1),
                               ("beyond_share", net, None, 1), ("gain", a["gain"], a["n"], 25200), ("lead", a["lead"], a["n"], 25200), ("false_cost", a["false"], a["n"], 25200)):  # fmt: skip
        v, d = x.to_numpy() * unit, None if den is None else den.to_numpy()
        for kind, y in (("alone", v), ("minus present", v - v[:, [j]])):
            z = interval(y, d, rng)
            z.insert(0, "tool", tools)
            z.insert(1, "measure", name)
            z.insert(2, "kind", kind)
            z["windows"] = len(v)
            out.append(z)
    return pd.concat(out)


def stability(r, tools=CLOSES, draws=2000, seed=29):
    """Share of window draws in which each tool is chosen by the frozen rule."""
    rng = np.random.default_rng(seed)
    s, a = by_window(r, tools)
    ws = a["n"].index
    sc = s["score"].reindex(ws)
    hit = {}
    for _ in range(draws):
        w = np.bincount(rng.integers(0, len(ws), len(ws)), minlength=len(ws)).astype(float)
        x = rates(a, w)
        have = sc.notna().all(axis=1).to_numpy()
        score = (w[have] @ sc.to_numpy()[have]) / max(w[have].sum(), 1)
        i, _ = choose(score, x)
        if i < 0:
            i, _ = choose(score, x, 2.0)
        k = tools[i] if i >= 0 else "none"
        hit[k] = hit.get(k, 0) + 1 / draws
    return pd.Series(hit).sort_values(ascending=False)


def periods(r, tools=CLOSES):
    f = r["falls"][r["falls"].tool.isin(tools) & (r["falls"].depth >= 0.2)]
    era = pd.cut(f.low.dt.year, [1800, 1969, 1994, 2009, 2100], labels=["to 1969", "1970-94", "1995-2009", "2010-21"])
    g = r["agg"][r["agg"].tool.isin(tools)].groupby(["p", "tool"], observed=True)[["gain", "lead", "n", "false", "small"]].sum()
    out = pd.DataFrame({"gain": g["gain"] / g["n"] * 25200, "lead": g["lead"] / g["n"] * 25200, "false_cost": g["false"] / g["n"] * 25200, "small": g["small"] / g["n"] * 25200})
    k = f.assign(p=era).groupby(["p", "tool", "w"], observed=True)[["avoided", "score", "out"]].mean().groupby(["p", "tool"], observed=True).mean()
    return out.join(k)


def named(r, tools):
    """The falls everybody knows, on the US market and as a mean over the other markets that fell then."""
    f = r["falls"]
    list_ = [("1929-32", "1929-08", "1932-08"), ("1937-38", "1937-01", "1938-06"), ("1973-74", "1972-12", "1974-12"), ("1987", "1987-07", "1988-02"), ("1998", "1998-03", "1998-12"),
             ("2000-03", "2000-01", "2003-06"), ("2007-09", "2007-05", "2009-04"), ("2011", "2011-01", "2012-01"), ("2015-16", "2015-04", "2016-03"), ("2018", "2018-01", "2019-01"), ("2020", "2020-01", "2020-05")]  # fmt: skip
    out = []
    for name, a, b in list_:
        x = f[(f.high >= a) & (f.low <= pd.Timestamp(b) + pd.offsets.MonthEnd(0)) & f.tool.isin(tools)]
        for where, y in (("US market", x[x.market == "US market"]), ("others", x[x.market != "US market"])):
            for t, z in y.groupby("tool"):
                out.append({"fall": name, "where": where, "tool": t, "falls": len(z), "depth": z.depth.mean(), "rule_loss": z.rule_loss.mean(), "avoided": z.avoided.mean(), "exit_loss": z.exit_loss.mean(), "entry_gain": z.entry_gain.mean(), "missed_log": z.missed_log.mean(), "up": z.up.mean(), "fast": z.fast.mean()})
    return pd.DataFrame(out)


def owner_share(r, tools=CLOSES, draws=500, block=6, seed=30):
    """Share of resampled histories (finished months, blocks of six) in which the owner's measure holds."""
    out = []
    for m in r["rows"].market.unique():
        have = [t for t in tools if (m, t) in r["months"]]
        net = np.column_stack([r["months"][m, t]["net"] for t in have])
        held = r["months"][m, have[0]]["held"].to_numpy()
        n = len(held)
        rng = np.random.default_rng(seed)
        both = np.zeros((3, len(have)))
        for _ in range(draws):
            o = (rng.integers(0, n, n // block + 1)[:, None] + np.arange(block)).ravel()[:n] % n
            c, h = np.cumsum(net[o], 0), np.cumsum(held[o])
            dd = np.exp((c - np.maximum.accumulate(np.maximum(c, 0), 0)).min(0)) - 1
            dh = np.exp((h - np.maximum.accumulate(np.maximum(h, 0))).min()) - 1
            g, q = c[-1] >= h[-1], dd >= dh * 2 / 3
            both += np.array([g & q, g, q]) / draws
        out.append(pd.DataFrame(both.T, have, ["both", "growth", "loss"]).assign(market=m))
    return pd.concat(out)


def sensitivities(r):
    us, eu = ["US market"], [m for m in r["rows"].market.unique() if m not in EUROPE]
    rows = []
    for name, x, k, deep in (
        ("as fixed", r, 1.0, 0.2), ("bounds halved", r, 0.5, 0.2), ("bounds doubled", r, 2.0, 0.2), ("without 2007-09", keep(r, drop_w=[2007]), 1.0, 0.2),
        ("without Europe", keep(r, markets=eu), 1.0, 0.2), ("US market alone", keep(r, markets=us), 1.0, 0.2), ("from 2010", keep(r, periods=["2010-21"]), 1.0, 0.2),
        ("falls of 30% and more", r, 1.0, 0.3),
    ):  # fmt: skip
        t, doubled, ok = pick(x, k=k, deep=deep)
        rows.append({"case": name, "chosen": t, "bounds had to be doubled": doubled, "inside": len(ok), "names": " ".join(ok)})
    return pd.DataFrame(rows)


def noise(tools=CLOSES):
    """Gain at the same exposure and share of falls avoided where nothing can be known."""
    out = {}
    w = load("walks")["rows"]
    f = load("walks")["falls"]
    g = w.pivot(index="market", columns="tool", values="gain")
    out["walk_gain"], out["walk_t"] = g.mean(), g.mean() / (g.std() / len(g) ** 0.5)
    big = f[f.depth >= 0.2]
    out["walk_avoided"], out["walk_const"] = big.groupby("tool").avoided.mean(), big.groupby("tool").const_avoided.mean()
    for b in (21, 1):
        gain, score = [], []
        for k in range(10):
            r = load(f"shuffle{b}_{k}")
            a = r["agg"].groupby("tool")[["gain", "n"]].sum()
            gain.append(a["gain"] / a["n"] * 25200)
            z = r["falls"][r["falls"].depth >= 0.2]
            score.append(z.groupby(["tool", "w"]).avoided.mean().groupby("tool").mean() - z.groupby(["tool", "w"]).const_avoided.mean().groupby("tool").mean())
        gain = pd.concat(gain, axis=1)
        out[f"shuffle{b}_gain"], out[f"shuffle{b}_worst"], out[f"shuffle{b}_best"], out[f"shuffle{b}_runs"] = gain.mean(axis=1), gain.min(axis=1), gain.max(axis=1), gain.notna().sum(axis=1)
        out[f"shuffle{b}_beyond"] = pd.concat(score, axis=1).mean(axis=1)
    return pd.DataFrame(out).loc[tools]


def near(tab):
    """Score, gain and costs of the two neighbours of every tool."""
    out = tab[["score", "gain", "lead", "cost_small", "exits"]].copy()
    for k, name in ((0, "shorter"), (1, "longer")):
        x = table(load(f"near{k}"))[["score", "gain", "lead", "cost_small", "exits"]]
        out = out.join(x.add_suffix(f"_{name}"))
    return out.loc[[t for t in CLOSES if t in out.index]]


def bitcoin():
    with (OUT / "main.pkl").open("rb") as f:
        r = pickle.load(f)
    x, y = r["rows"], r["falls"]
    x = x[x.market == "Bitcoin"].set_index("tool")
    y = y[(y.market == "Bitcoin") & (y.depth >= 0.5)]
    z = y.groupby("tool").agg(falls=("depth", "size"), avoided=("avoided", "mean"), out=("out", "mean"), missed=("missed_log", "mean"))
    keep_ = ["years", "cagr", "held_cagr", "const_cagr", "mdd", "held_mdd", "const_mdd", "gain", "avg", "exits", "false_cost", "owner"]
    return x[keep_].join(z)


def repaired(r, tools=CLOSES):
    """After the outcome, no part of the protocol: the score less what the same average share would have scored."""
    s, a = by_window(r, tools)
    f = r["falls"][(r["falls"].depth >= 0.2) & r["falls"].tool.isin(tools)]
    avg = r["rows"].set_index(["market", "tool"]).avg
    c = f.assign(c=(f.const_avoided + 1 - avg.reindex(pd.MultiIndex.from_frame(f[["market", "tool"]])).to_numpy()) / 2)
    net = (s["score"] - c.pivot_table(index="w", columns="tool", values="c", aggfunc="mean").reindex(columns=tools)).mean().to_numpy()
    x = rates(a)
    return {(k, n): tools[choose(v, x, k)[0]] for k in (1.0, 2.0) for n, v in (("score as fixed", s["score"].mean().to_numpy()), ("score beyond the same share", net))}


def main():
    pd.set_option("display.width", 260)
    pd.set_option("display.max_columns", 60)
    pd.set_option("display.max_rows", 400)
    TABLES.mkdir(exist_ok=True)
    r = load("main")
    tab = table(r)
    tab.to_csv(TABLES / "all_tools.csv", float_format="%.4f")
    pd.DataFrame({"family": {t: SETTINGS["tools"][t]["family"] for t in CLOSES}}).join(tab[["fast", "slow", "avoided", "false_cost", "exits", "gain", "avg"]]).to_csv(TABLES / "frontier.csv", float_format="%.4f", index_label="tool")
    print("CHOICE:", pick(r)[:2])
    s = sensitivities(r)
    s.to_csv(TABLES / "sensitivity.csv", index=False)
    print(s.to_string())
    q = stability(r)
    q.to_csv(TABLES / "stability.csv", header=["share"], index_label="tool", float_format="%.4f")
    print(q.round(3).to_string())
    iv = intervals(r)
    iv.to_csv(TABLES / "intervals.csv", index=False, float_format="%.4f")
    z = iv[(iv.kind == "minus present") & ((iv.sim_lo > 0) | (iv.sim_hi < 0))]
    print("beyond the max-t band against the present filter")
    print(z.round(3).to_string())
    periods(r).to_csv(TABLES / "periods.csv", float_format="%.4f")
    named(r, CLOSES).to_csv(TABLES / "named_falls.csv", index=False, float_format="%.4f")
    o = owner_share(r)
    o.to_csv(TABLES / "owner_share.csv", float_format="%.4f", index_label="tool")
    f = r["falls"][r["falls"].tool == "present"]
    print("falls counted", {k: int((f.depth >= k).sum()) for k in (0.15, 0.2, 0.3)}, "windows", {k: f[f.depth >= k].w.nunique() for k in (0.15, 0.2, 0.3)}, "fast", int(f.fast.sum()), "windows fast", f[f.fast].w.nunique(), "slow", f[~f.fast].w.nunique())
    print("after the outcome:", repaired(r))
    t25 = table(load("main25"))
    t25.to_csv(TABLES / "all_tools_25bp.csv", float_format="%.4f")
    bitcoin().to_csv(TABLES / "bitcoin.csv", float_format="%.4f")
    near(tab).to_csv(TABLES / "neighbours.csv", float_format="%.4f")
    pd.read_pickle(OUT / "rerun.pkl").groupby("tool").mean().to_csv(TABLES / "rerun_us.csv", float_format="%.4f")
    noise().to_csv(TABLES / "noise.csv", float_format="%.4f")
    (HERE / "trials.csv").unlink(missing_ok=True)
    log_trials(tab, "default, 10 bp", "30 stock markets")
    log_trials(t25, "default, 25 bp", "30 stock markets")
    for k, name in ((0, "neighbour x0.8"), (1, "neighbour x1.25")):
        log_trials(table(load(f"near{k}")), name, "30 stock markets")
    with (HERE / "trials.csv").open("a", newline="") as f:
        w = csv.writer(f)
        for t, x in bitcoin().iterrows():
            w.writerow([f"tt_{t}", "default, 10 bp", "Bitcoin", "to 2024-12-31", f"cagr {x.cagr:.3f}, mdd {x.mdd:.2f}, gain {x.gain:.1f}", date.today()])
        for t, x in pd.read_csv(TABLES / "rerun_us.csv").set_index("tool").iterrows():
            w.writerow([f"tt_{t}", "rule run again on 200 resampled markets", "US market", "to 2021-12-31", f"owner's measure {x.both:.2f}", date.today()])
    return r, tab


if __name__ == "__main__":
    main()
