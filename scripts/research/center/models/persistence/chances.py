# ruff: noqa: E501
"""ml_setting_persistence, part 5: how often each verdict comes out under truths that are known.

    $P scripts/research_center.py run -- $P scripts/research/center/models/persistence/chances.py [worlds]
    $P scripts/research_center.py run -- $P scripts/research/center/models/persistence/chances.py prices [worlds]

83 truths through the final measure: the 70 of the planning code (r01_plan_gain.py), rules that earn nothing or lose, and four
rankings held fixed over all worlds. Demeaned real books, a random sign for each calendar year, planted returns after costs.
"True" value of a world: the same picks and trades without the noise, at the same volatilities. Where the truth itself is the
same in every world, the size is also measured against the mean estimate over the worlds ("_mean").
`prices`: random daily prices without any predictability through books.py, with and without cost and a common drift.
Writes one line a truth to chances.csv as it goes; no figure of the real books is computed.
"""
from __future__ import annotations

import sys
import time
from multiprocessing import Pool
from pathlib import Path

import books
import madeup
import measure
import numpy as np
import pandas as pd

OUT = Path("/private/tmp/claude-501/s/348917095205/scratchpad/ml_persistence/chances")
STATE: dict = {}


def truths() -> list[dict]:
    out = []
    for shape in madeup.SHAPES:
        smooth = shape == "smooth"
        for shared in (False, True) if smooth else (True,):
            out += [{"shape": shape, "shared": shared, "spread": t} for t in ((0, .05, .1, .15, .2, .3) if smooth else (.07, .12, .18))]
    out += [{"length": n, "shared": s, "spread": t} for n in (20, 10, 5) for s in (False, True) for t in (.05, .1, .15, .2, .3)]
    out += [{"spread": .3, "only": f} for f in measure.FAMILY_PARTS]
    out += [{"level": b, "length": n, "spread": t} for b in (.1, .5) for n in (0, 10) for t in (0, .1, .2)]
    out += [{"level": b, "spread": t} for b in (0.0, -.15, -.3) for t in (0, .1, .2)]
    out += [{"shared": True, "fixed": True, "spread": t} for t in (.15, .3) for _ in range(2)]
    return out


def one_truth(job) -> dict:
    number, case, count = job
    if not STATE:
        STATE["cfg"] = books.config()
        STATE["units"] = books.real_units(STATE["cfg"])
    cfg, units = STATE["cfg"], STATE["units"]
    world = madeup.Planted(units, count, seed=50 + number, **case)

    ratio, weight = np.zeros(count), 0

    def look(tab, i, p):
        nonlocal ratio, weight
        u, rate = units[i], units[i].bps / 1e4
        true, months = world.truth(i), true_months(p)

        def of(name):
            return np.take_along_axis(true, p.pick[name][..., None], 2)[..., 0] - rate * p.turnover[name]
        clean = {"average": true.mean(2) - rate * p.turnover["average"], "singles": true - rate * u.trades.own, "choice": of("choice")}
        if p.window_old.any():
            clean["old"] = of("old")
        for name, other in (("D", "average"), ("F", "old"), ("K", "singles"), ("smoothing", "singles")):
            if other not in clean:
                continue
            now = months[name]
            left = "average" if name == "smoothing" else "choice"
            x = np.full(p.net["choice"].shape, np.nan)
            a, b = (clean[q][:, now] / measure.volatility(p.net[q][:, now]) for q in (left, other))
            x[:, now] = a - (b.mean(2) if b.ndim == 3 else b)
            tab.add("true " + name, i, x)
        n = p.window.sum()
        ratio = ratio + n * (measure.volatility(p.net["choice"][:, p.window]) / measure.volatility(p.net["average"][:, p.window]))[:, 0]
        weight += n

    def true_months(p):
        return {"D": p.window, "F": p.window_old, "K": p.window, "smoothing": p.window}

    tab, _ = measure.primary(units, world, cfg, look=look)
    v = measure.verdict_numbers(tab, cfg)
    given = v["raw"] != 3
    same = case.get("fixed", False) or case["spread"] == 0 or case.get("shape", "smooth") != "smooth"
    out = {"shape": "smooth", "length": 0, "shared": False, "level": 0.3, "only": "", "fixed": False, **case, "worlds": count}
    out.update({"pays": (v["number"] == 1).mean(), "average": (v["number"] == 2).mean(), "undecided": (v["number"] == 3).mean(),
                "raw_pays": (v["raw"] == 1).mean(), "raw_average": (v["raw"] == 2).mean(), "raw_undecided": (~given).mean(),
                "F_shown": v["F_shown"].mean(), "F_shown_but_hangs": v["F_hangs"].mean(),
                "above_zero_not_picked": v["above_not_picked"].mean(), "both_conditions": v["both"].mean(), "earned_nothing": v["earned_nothing"].mean(),
                "volatility_choice_to_average": (ratio / weight).mean(), "smoothing": tab.get("true smoothing")["value"].mean(),
                "withdrawn": (given & (v["number"] == 3)).mean(), **{f"withdraws: {k}": f.mean() for k, f in v["fails"].items()}})
    for q in "DFK":
        e, t = tab.get(q), tab.get("true " + q)["value"]
        m = e["value"].mean()
        out.update({f"{q}_true": t.mean(), f"{q}_mean": m, f"{q}_error_real": (e["value"] - t).std(), f"{q}_error_stated": e["se"].mean(),
                    f"{q}_above_0": (e["lo"] > 0).mean(), f"{q}_lower_above_truth": (e["lo"] > t + 1e-12).mean(), f"{q}_upper_below_truth": (e["hi"] < t - 1e-12).mean(),
                    f"{q}_lower_above_mean": (e["lo"] > m).mean() if same else np.nan, f"{q}_upper_below_mean": (e["hi"] < m).mean() if same else np.nan})
    return {"number": number, **{k: float(x) if isinstance(x, np.floating) else x for k, x in out.items()}}


def one_price_world(job) -> list[dict]:
    seed, drift = job
    if "shape" not in STATE:
        STATE["cfg"] = books.config()
        STATE["shape"] = books.shape_of_data(STATE["cfg"])
    cfg, rows = STATE["cfg"], []
    units = madeup.random_units(STATE["shape"], cfg, seed, drift)
    for cost in (False, True):
        now = units if cost else [books.replace(u, bps=0.0) for u in units]

        def look(tab, i, p):
            tab.compare("smoothing", i, p.net["average"], p.net["singles"], p.window)
        tab, _ = measure.primary(now, [u.gross[None] for u in now], cfg, look=look)
        v = measure.verdict_numbers(tab, cfg)
        row = {"seed": seed, "drift": drift, "cost": cost, "verdict": v["number"][0], "raw": v["raw"][0], "F_shown": v["F_shown"][0], "F_hangs": v["F_hangs"][0],
               "above_not_picked": v["above_not_picked"][0], "earned_nothing": v["earned_nothing"][0],
               "Sharpe of the average": tab.get("Sharpe of the average")["value"][0], "smoothing": tab.get("smoothing")["value"][0]}
        for q in "DFK":
            row.update({f"{q}_{k}" if k != "value" else q: x[0] for k, x in tab.get(q).items() if k != "unit_years"})
        rows.append(row)
    return rows


def prices_summary(t: pd.DataFrame) -> pd.DataFrame:
    out = []
    for (drift, cost), g in t.groupby(["drift", "cost"]):
        row = {"drift": drift, "cost": cost, "worlds": len(g), **{k: g[k].mean() for k in ("Sharpe of the average", "smoothing")},
               "pays": (g["verdict"] == 1).mean(), "average": (g["verdict"] == 2).mean(), "undecided": (g["verdict"] == 3).mean(),
               **{k: g[k].mean() for k in ("F_shown", "F_hangs", "above_not_picked", "earned_nothing")}}
        for q in "DFK":
            m = g[q].mean()
            row.update({q: m, f"{q}_se_of_mean": g[q].std() / np.sqrt(len(g)), f"{q}_error_real": g[q].std(), f"{q}_error_stated": g[f"{q}_se"].mean(),
                        f"{q}_lower_above_mean": (g[f"{q}_lo"] > m).mean(), f"{q}_upper_below_mean": (g[f"{q}_hi"] < m).mean(),
                        f"{q}_above_0": (g[f"{q}_lo"] > 0).mean(), f"{q}_below_0": (g[f"{q}_hi"] < 0).mean()})
        out.append(row)
    return pd.DataFrame(out)


def main() -> None:
    prices = sys.argv[1:2] == ["prices"]
    rest = sys.argv[2:] if prices else sys.argv[1:]
    count = int(rest[0]) if rest else 200 if prices else 1500
    OUT.mkdir(parents=True, exist_ok=True)
    began, rows = time.time(), []
    with Pool(2) as pool:
        if prices:
            for n, r in enumerate(pool.imap(one_price_world, [(100 + i, d) for i in range(count) for d in (0.0, 0.4)]), 1):
                rows += r
                if n % 40 == 0 or n == 2 * count:
                    t = pd.DataFrame(rows)
                    t.to_csv(OUT / "prices_worlds.csv", index=False, float_format="%.5f")
                    prices_summary(t).to_csv(OUT / "prices.csv", index=False, float_format="%.4f")
                    print(n, f"{time.time() - began:.0f} s", flush=True)
            print(prices_summary(t).round(3).T.to_string())
            return
        for r in pool.imap(one_truth, [(i, c, count) for i, c in enumerate(truths())]):
            rows.append(r)
            pd.DataFrame(rows).to_csv(OUT / "chances.csv", index=False, float_format="%.4f")
            print(r["number"], r["shape"], r["length"], "one" if r["shared"] else "own", r["spread"], r["only"], r["level"],
                  f"| {r['pays']:.2f} {r['average']:.2f} {r['undecided']:.2f} | D {r['D_true']:+.3f} | F shown {r['F_shown']:.2f} | {time.time() - began:.0f} s", flush=True)


if __name__ == "__main__":
    main()
