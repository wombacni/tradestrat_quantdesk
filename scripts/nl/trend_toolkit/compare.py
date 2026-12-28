# ruff: noqa: E501
"""Runs the protocol (docs/research/lines/high_return/trend_toolkit/PROTOCOL.md). Results go to the scratch folder;
report.py turns them into the small tables that are kept.

    python scripts/nl/trend_toolkit/compare.py main | near | noise | rerun
"""

from __future__ import annotations

import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from trend_toolkit import data, exposure, measure, names, neighbours, state  # noqa: E402
from trend_toolkit.registry import needs  # noqa: E402

OUT = Path(os.environ.get("TT_OUT", "/private/tmp/claude-501/s/458681496549/scratchpad/tt"))
WARM = 504
SLOW = ("hmm2", "jump_model", "bocpd", "logit", "vote", "l1_filter")
PERIODS = (("to 1969", "1900", "1969"), ("1970-94", "1970", "1994"), ("1995-2009", "1995", "2009"), ("2010-21", "2010", "2021"))
BTC_STEPS = (0.10, 0.25, 0.35, 0.50, 0.70)


def window(ix, start=2007):
    y = pd.DatetimeIndex(ix).year.to_numpy()
    return start + (y - start) // 3 * 3


def judged(d, name):
    """First judged row: two years after the start, or after the first bar the tool can use."""
    need = needs(name)
    if need == "close":
        return WARM
    col = d["high"] if need == "hl" else d["volume"]
    first = col.first_valid_index()
    return None if first is None else max(WARM, d.index.get_loc(first) + WARM)


def measure_tool(d, name, e, start, bps, steps, ppy, fmap):
    q, x = d.iloc[start:], e.iloc[start:].to_numpy()
    row, falls, (net, const, held), sp = measure.one(q, x, bps, steps, ppy, fmap)
    w = window(q.index)
    day = pd.DataFrame({"w": w, "gain": net - const, "lead": np.log1p(net) - np.log1p(held), "n": 1,
                        "p": pd.cut(q.index.year, [1800, 1969, 1994, 2009, 2100], labels=[p[0] for p in PERIODS])})
    at = np.maximum(sp["a"].to_numpy() - 1, 0)  # day of the exit close
    cost, real = (sp["w"] * sp["cost"]).to_numpy(), ~sp["first"].to_numpy()
    for col, v in (("small", cost * (sp["cls"] == 0)), ("false", cost * (cost > 0) * real), ("exits", sp["w"] * real)):
        day[col] = np.bincount(at, np.asarray(v, float), len(q)) if len(sp) else 0.0
    cols = ["gain", "lead", "n", "small", "false", "exits"]
    agg = day.groupby(["w", "p"], observed=True)[cols].sum().reset_index()
    month = pd.PeriodIndex(q.index, freq="M")
    m = pd.DataFrame({"net": np.log1p(net), "held": np.log1p(held)}).groupby(month).sum()
    return row, falls, agg, m


def one_market(job):
    name, d, bps, tools, change = job
    btc = name == "Bitcoin"
    steps, ppy = (BTC_STEPS, 365) if btc else ((0.05, 0.10, 0.15, 0.20, 0.30), 252)
    cache, maps, out, secs = {}, {}, [], {}
    for t in tools:
        start = judged(d, t)
        if start is None or len(d) - start < 5 * 252:
            continue
        clock = time.time()
        s = state(t, d, cache, **change.get(t, {}))["state"]
        cache[t] = s
        e = exposure(t, d, s)
        secs[t] = time.time() - clock
        for alt, x in ((t, e),) if start == WARM else ((t, e), ("present on the days of " + t, exposure("present", d))):
            if start not in maps:
                r = d["ret"].iloc[start:].to_numpy()
                maps[start] = measure.fall_map(np.concatenate([[1.0], np.cumprod(1 + r)]), steps)
            row, falls, agg, m = measure_tool(d, t, x, start, bps, steps, ppy, maps[start])
            out.append((alt, row, falls, agg, m))
    return name, out, secs


def run(markets, tools, bps=10, change=None, workers=3, tag=None):
    jobs = [(n, d, bps, tools, change or {}) for n, d in sorted(markets.items(), key=lambda x: -len(x[1]))]
    rows, falls, aggs, months = [], [], [], {}
    with ProcessPoolExecutor(workers) as pool:
        for name, out, _ in pool.map(one_market, jobs):
            for t, row, f, agg, m in out:
                rows.append({"market": name, "tool": t, **row})
                falls += [{"market": name, "tool": t, **x} for x in f]
                aggs.append(agg.assign(market=name, tool=t))
                months[name, t] = m
    res = {"rows": pd.DataFrame(rows), "falls": pd.DataFrame(falls), "agg": pd.concat(aggs, ignore_index=True), "months": months}
    if tag:
        with (OUT / f"{tag}.pkl").open("wb") as f:
            pickle.dump(res, f)
    return res


# ------------------------------------------------------------------------------------ noise


def walks(count=60, n=8064, seed=2812):
    """Clustering volatility (GARCH), fat tails, a premium of 0.03 daily deviations, cash at 3% a year."""
    out = {}
    for k in range(count):
        rng = np.random.default_rng([seed, k])
        z = rng.standard_t(6, n) / 1.5**0.5
        vol, h, r = 0.011, 0.011**2, np.empty(n)
        for i in range(n):
            r[i] = h**0.5 * z[i]
            h = vol**2 * 0.01 + 0.08 * r[i] ** 2 + 0.91 * h
        ix = pd.bdate_range("1990-01-01", periods=n)
        rf = 0.03 / 252
        d = data.frame(pd.Series(np.expm1(r) + rf + 0.03 * vol, ix), pd.Series(rf, ix))
        out[f"walk {k}"] = fake_bars(d, rng)
    return out


def fake_bars(d, rng):
    c = d["close"].to_numpy()
    prev = np.concatenate([[c[0]], c[:-1]])
    size = np.abs(rng.standard_normal((2, len(c)))) * 0.004
    d["open"], d["volume"] = prev, np.exp(0.3 * rng.standard_normal(len(c)) + 10)
    d["high"], d["low"] = np.maximum(c, prev) * (1 + size[0]), np.minimum(c, prev) * (1 - size[1])
    return d


def shuffled(markets, block, seed):
    """The calendar cut into blocks and put in a new order, the same for all markets."""
    rng = np.random.default_rng([seed, block])
    cal = pd.DatetimeIndex(sorted(set().union(*[d.index for d in markets.values()])))
    b = np.arange(len(cal)) // block
    rank = rng.permutation(b.max() + 1)
    out = {}
    for name, d in markets.items():
        k = b[cal.get_indexer(d.index)]
        o = np.lexsort((np.arange(len(k)), rank[k]))
        x = d.iloc[o]
        new = pd.DataFrame({"close": np.cumprod(1 + x["ret"].to_numpy()), "ret": x["ret"].to_numpy(), "rf": x["rf"].to_numpy()}, d.index)
        for c in ("open", "high", "low"):
            new[c] = (x[c] / x["close"]).to_numpy() * new["close"].to_numpy()
        new["volume"] = x["volume"].to_numpy()
        out[name] = new
    return out


def resampled(d, block, seed):
    """One made-up history of the same length from blocks of the real one (returns and cash together)."""
    rng = np.random.default_rng([seed, block])
    n = len(d)
    o = np.concatenate([np.arange(a, a + block) % n for a in rng.integers(0, n, n // block + 1)])[:n]
    ix = d.index
    out = data.frame(pd.Series(d["ret"].to_numpy()[o], ix), pd.Series(d["rf"].to_numpy()[o], ix))
    return out


def rerun_job(job):
    d, k, tools = job
    x = resampled(d, 252, k)
    _, out, _ = one_market(("US market", x, 10, tools, {}))
    return [(t, row["owner"], row["cagr"] >= row["held_cagr"], row["mdd"] >= row["held_mdd"] * 2 / 3, row["lead"]) for t, row, *_ in out]


def main(mode):
    clock = time.time()
    every = names()
    if mode == "main":
        m = data.markets(btc=True)
        run(m, every, 10, tag="main")
        run(m, every, 25, tag="main25")
    elif mode == "near":
        m = data.markets()
        for k in (0, 1):
            ch = {n: neighbours(n)[k] for n in every if neighbours(n)}
            run(m, [n for n in every if n in ch and needs(n) == "close"], 10, ch, tag=f"near{k}")
    elif mode == "noise":
        run(walks(), every, 10, tag="walks")
        m = data.markets()
        quick = [n for n in every if n not in SLOW and needs(n) == "close"]
        for block in (21, 1):
            for k in range(10):
                run(shuffled(m, block, k), [n for n in every if needs(n) == "close"] if k < 2 else quick, 10, tag=f"shuffle{block}_{k}")
                print(block, k, round(time.time() - clock), flush=True)
    elif mode == "rerun":
        d = data.markets()["US market"]
        quick = [n for n in every if n not in SLOW and needs(n) == "close"]
        with ProcessPoolExecutor(3) as pool:
            res = [x for part in pool.map(rerun_job, [(d, k, quick) for k in range(200)]) for x in part]
        pd.DataFrame(res, columns=["tool", "both", "growth", "loss", "lead"]).to_pickle(OUT / "rerun.pkl")
    print(mode, "seconds", round(time.time() - clock))


if __name__ == "__main__":
    main(sys.argv[1])
