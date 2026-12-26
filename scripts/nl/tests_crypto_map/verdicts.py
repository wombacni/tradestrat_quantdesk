"""From results to the table of the 166 tests: p-values, the two families, the plan's words."""

from __future__ import annotations

import numpy as np
import pandas as pd
from crypto_base import stats
from crypto_base.settings import CONFIG as BASE

from . import measure as ms
from .settings import BLOCK, CONFIG, UNIT, Cell, null_of

CLASSES = BASE["classes"]["names"]


def decided(r: ms.Result, draws: int, seed: int) -> dict:
    """p, direction and the sample that decides. Short level: after costs, and one of the two
    groups must be held long (``direction``: which). Drawn deals, where there are any, stand in the
    place of the normal tail. ``deal``, ``boot``: the two parts of the p of each direction."""
    c = r.cell
    kind, block = UNIT[c.level], BLOCK[c.level]

    def ways(s):
        return stats.both_ways(s, kind, block, draws, seed, drawn_alone=True)
    if r.net is None:
        both = [ways(s) for s in r.samples]
        parts = {k: {s: max(x[i][s] for x in both) for s in (1, -1)}
                 for i, k in enumerate(("deal", "boot"))}
        p, way = stats.combine([{s: max(d[s], b[s]) for s in (1, -1)} for d, b in both], c.sided)
        return {"p": p, "direction": way, "used": r.samples, "sign": float(way), **parts}
    both = {side: [ways(s) for s in samples] for side, samples in r.net.items()}
    parts = {k: {side: max(x[i][1] for x in both[side]) for side in both}
             for i, k in enumerate(("deal", "boot"))}
    worst = {side: max(max(d[1], b[1]) for d, b in both[side]) for side in both}
    way = 1 if worst[1] <= worst[-1] else -1
    return {"p": min(1.0, 2 * worst[way]), "direction": way, "used": r.net[way], "sign": 1.0,
            **parts}


def free_p(r: ms.Result, draws: int, seed: int) -> float:
    """Before costs, bootstrap and placebo where it is known: what the noise check looks at on the
    short level, where a cost would hide any bias."""
    by = [stats.sides(s, UNIT[r.cell.level], BLOCK[r.cell.level], draws, seed) for s in r.samples]
    return stats.combine(by, r.cell.sided)[0]


def row(r: ms.Result, draws: int, seed: int) -> dict:
    c, got = r.cell, decided(r, draws, seed)
    s = got["used"][0]
    est = s.estimate()
    boot = s.bootstrap(draws, BLOCK[c.level], seed)
    sd = max(float(boot.std()) if len(boot) else np.nan, s.placebo()[1])
    out = {"cell": c.name, "family": c.family, "control": c.control, "level": c.level,
           "horizon": c.h, "small_only": c.small, "p": 1.0 if c.beside else got["p"],
           "p_beside": got["p"] if c.beside else np.nan, "direction": got["direction"],
           **{f"{k}_{n}": got[k][s] for k in ("deal", "boot")
              for n, s in (("up", 1), ("down", -1))},
           "null": null_of(c), "times_a_basket": r.vol is None,
           **{k: s.estimate() for k, s in r.beside.items()},
           "same_volatility": np.nan if r.vol is None else r.vol.estimate(),
           "estimate": est, "error": sd, "events": int(s.n[:, 0].sum()),
           "events_other": int(s.n[:, 1].sum()), "units": int((s.n[:, 0] > 0).sum()),
           "enough": s.enough(UNIT[c.level]),
           "found_with_80": stats.least_effect(sd) if np.isfinite(sd) else np.nan,
           "from_best_month": s.from_best_month(), "plain_mean": s.estimate(plain=True),
           "without_best_year": s.without_best_year(got["sign"]),
           **{f"half_{k}": v for k, v in enumerate(s.halves(), 1)},
           **{n: s.of_class(g) for g, n in enumerate(CLASSES)},
           **{f"year_{y}": v for y, v in s.years().items()}}
    for name, x in zip(c.readings, got["used"], strict=True):
        out[f"mean_{name}"] = x.estimate()
    if r.net is not None:
        out["before_costs"] = r.samples[0].estimate()
        out["p_before_costs"] = free_p(r, draws, seed)
    return out | {f"tail_{k}": v for k, v in r.tails.items()}


def table(results: dict[str, ms.Result], risk: dict[str, dict], cells: list[Cell], draws: int,
          seed: int = 1) -> pd.DataFrame:
    """One row per test, every test, in the plan's order. A test without data has p = 1."""
    out = []
    for c in cells:
        if c.control == "risk":
            # sizing by volatility softens the worst weeks wherever volatility clusters: known, no
            # discovery. It is the yardstick of the others; its own p stands beside
            g, known = risk.get(c.name, {"p": 1.0}), c.of["overlay"] in CONFIG["yardstick"]
            out.append({"cell": c.name, "family": c.family, "control": "risk", "level": c.level,
                        "direction": 1, "null": null_of(c),
                        **{k: v for k, v in g.items() if not isinstance(v, (list, dict))},
                        "p": 1.0 if known else g["p"], "p_beside": g["p"] if known else np.nan})
        elif c.name in results:
            out.append(row(results[c.name], draws, seed))
        else:
            out.append({"cell": c.name, "family": c.family, "control": c.control,
                        "level": c.level, "p": 1.0, "direction": 0, "small_only": c.small,
                        "null": null_of(c), "times_a_basket": False, "enough": False})
    return steady(form_sets(pd.DataFrame(out)))


def form_sets(t: pd.DataFrame) -> pd.DataFrame:
    """The false-discovery set of each family: 154 price tests, 12 risk tests."""
    t["in_set"] = False
    for _, g in t.groupby("control"):
        t.loc[g.index, "in_set"] = stats.benjamini_hochberg(g["p"].to_numpy(float))
    return t


def to_confirm(t: pd.DataFrame, cells: list[Cell]) -> list[Cell]:
    """The cells that get their deals drawn before the set is formed: the formula's p lies below 0.2
    in one direction at least. The normal tail errs both ways: too small where rare gains are large,
    far too large on the other side. T1 has no deals. A direction whose bootstrap alone, doubled,
    exceeds the rate of the family (0.10) cannot enter the set whatever the deals say, nor help
    another cell in: it is not drawn, which changes no set and no p below 0.10."""
    if "deal_up" not in t:
        return []
    rate = BASE["stats"]["false_discovery"]
    near = np.zeros(len(t), dtype=bool)
    for way in ("up", "down"):
        near |= ((t[f"deal_{way}"] < CONFIG["confirm_below"]) & (2 * t[f"boot_{way}"] <= rate)
                 ).to_numpy()
    near = set(t.loc[near & (t["control"] == "price"), "cell"])
    return [c for c in cells if c.name in near and c.family != "T1" and not c.beside]


def confirmed(t: pd.DataFrame, again: dict[str, ms.Result], draws: int, seed: int) -> pd.DataFrame:
    """``again``: the same cells with drawn deals, whose p counts; the sets are formed on it. What
    hangs on the direction is written again too."""
    t = t.copy()
    t["p_first"], t["p_deals"] = t["p"], np.nan
    for i in t.index[t["cell"].isin(again)]:
        new = row(again[t.at[i, "cell"]], draws, seed)
        for k, v in new.items():
            if k in t.columns:
                t.at[i, k] = v
        t.at[i, "p_deals"] = new["p"]
    return steady(form_sets(t))


def steady(t: pd.DataFrame) -> pd.DataFrame:
    """Points 2 and 3 of the plan's section 6, and the sign against coins of the same volatility
    class. Cells that time a basket choose no coins; a new listing has no volatility yet."""
    t = t.copy()
    if "estimate" not in t:
        t["steady"] = False
        return t
    sign = np.where(t["estimate"] > 0, 1, -1)

    def same(k):
        return (np.sign(t[k]) == sign) if k in t else np.zeros(len(t), dtype=bool)
    two_of_three = sum(same(n).astype(int) for n in CLASSES) >= 2
    halves = same("half_1") & same("half_2")
    small = t["small_only"].fillna(False).astype(bool)
    basket = t["family"].isin(["D"])
    free = t["times_a_basket"].fillna(False).astype(bool)
    keeps = np.sign(t["same_volatility"].astype(float)) == t["direction"]
    t["steady"] = (same("without_best_year") & same("plain_mean") & (free | keeps)
                   & np.where(small | basket, halves, two_of_three))
    return t


def risk_passes(t: pd.DataFrame, risk: dict[str, dict]) -> pd.DataFrame:
    """An overlay passes on both bases together: in the set of 12, after costs at least the base at
    the same exposure in both halves, and not resting on one calendar year."""
    out = []
    names = sorted({c.split("_")[1] for c in risk})
    inside = dict(zip(t["cell"], t["in_set"], strict=True))
    for o in names:
        both = {b: risk[f"R_{o}_{b}"] for b in ("P1", "P2") if f"R_{o}_{b}" in risk}
        checks = {"in_set": all(inside.get(f"R_{o}_{b}", False) for b in both) and len(both) == 2,
                  "return_held": all(len(g.get("halves", [])) == 2 and min(g["halves"]) >= 0
                                     for g in both.values()),
                  "no_single_year": all(np.isfinite(g.get("without_worst_year", np.nan))
                                        and g["without_worst_year"] > 0 for g in both.values())}
        out.append({"overlay": o, **checks, "passes": all(checks.values())})
    return pd.DataFrame(out)
