"""The owner's measure, its three readings, and how often it passes (power), without any data."""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import funds, rules

CFG = funds.CFG
CLAIM, UNIT = CFG["claim"], CFG["costs"]["unit"]


def measure(held: pd.Series, filtered: pd.Series, years: float | None = None) -> dict:
    """Largest losses, their ratio, growth, and points a year behind the held fund."""
    n = years or rules.years(held.index)
    grow = [float(np.exp(np.log1p(x).sum() / n) - 1) for x in (held, filtered)]
    loss = [rules.largest_loss(x) for x in (held, filtered)]
    return {
        "held_growth": grow[0],
        "growth": grow[1],
        "behind": 100 * (grow[0] - grow[1]),
        "held_loss": loss[0],
        "loss": loss[1],
        "ratio": loss[1] / loss[0] if loss[0] < 0 else float("nan"),
    }


def reading(m: dict) -> str:
    if -m["held_loss"] < CLAIM["least_fall"]:
        return "NOT SHOWN"
    if m["ratio"] <= CLAIM["loss_ratio"] and m["behind"] <= CLAIM["margin"]:
        return "PASS"
    if m["ratio"] > CLAIM["against_ratio"] or m["behind"] > CLAIM["against_margin"]:
        return "AGAINST"
    return "NOT SHOWN"


def months(x: pd.Series) -> np.ndarray:
    return ((1 + x).groupby(x.index.to_period("M")).prod() - 1).to_numpy()


def boot(x, runs=5000, seed=1):
    """Points a year with the wider 95% range of month blocks of 1 and 3 (as in areas/)."""
    rng, n, best = np.random.default_rng(seed), len(x), (0.0, 0.0, 0.0)
    for b in (1, 3):
        i = (rng.integers(0, n, (runs, -(-n // b)))[..., None] + np.arange(b)).reshape(runs, -1)
        z = x[i[:, :n] % n].mean(1) * 1200
        best = max(best, (z.std(ddof=1), *np.percentile(z, [2.5, 97.5])))
    return (x.mean() * 1200, *best)


def resampled(pool: pd.DataFrame, months: int, block: int, rng) -> pd.DataFrame:
    """``months`` calendar months of daily rows, drawn in circular blocks of whole months."""
    parts = [x for _, x in pool.groupby(pool.index.to_period("M"))]
    starts = rng.integers(0, len(parts), -(-months // block))
    picks = [(s + j) % len(parts) for s in starts for j in range(block)][:months]
    first, out = pd.Period("2000-01", "M"), []
    for i, k in enumerate(picks):
        x = parts[k]
        begin = (first + i).to_timestamp()
        out.append(x.set_axis(begin + pd.to_timedelta(np.arange(len(x)), unit="D")))
    return pd.concat(out)


def power(pool: pd.DataFrame, forms, sims=None) -> dict:
    """Readings in made-up periods of the judged length. ``pool``: columns fund, market, cash. The
    rule runs again on every made-up market. ``worthless``: the shares held come from another
    made-up market, so that share and spells are right and the timing is not."""
    p = CFG["power"]
    rng = np.random.default_rng(p["seed"])
    total, warm = p["months"] + p["warm_up_months"], p["warm_up_months"]
    tally = {(f, k): [] for f in forms for k in ("as measured", "worthless")}
    before = dict.fromkeys(forms)
    for _ in range((sims or p["sims"]) + 1):
        x = resampled(pool, total, p["block_months"], rng)
        month = np.asarray((x.index.year - 2000) * 12 + x.index.month - 1)
        judged = x[month >= warm]
        for f in forms:
            e = rules.exposure(x["market"], f)[month >= warm]
            for kind, share in (("as measured", e), ("worthless", before[f])):
                if share is None:
                    continue
                if kind == "worthless":  # the other path, day by day
                    values = np.resize(share.to_numpy(), len(judged))
                    share = pd.Series(values, judged.index)
                net = rules.book(judged["fund"], judged["cash"], share, UNIT)
                m = measure(judged["fund"], net, p["months"] / 12)
                tally[f, kind].append((reading(m), m["ratio"], m["behind"], m["held_loss"]))
            before[f] = e
    out = {}
    for key, rows in tally.items():
        d = pd.DataFrame(rows, columns=["reading", "ratio", "behind", "held_loss"])
        share = d["reading"].value_counts(normalize=True)
        out[key] = {
            **{k: float(share.get(k, 0.0)) for k in ("PASS", "NOT SHOWN", "AGAINST")},
            "loss part": float((d["ratio"] <= CLAIM["loss_ratio"]).mean()),
            "growth part": float((d["behind"] <= CLAIM["margin"]).mean()),
            "no fall": float((d["held_loss"] > -CLAIM["least_fall"]).mean()),
            "median ratio": float(d["ratio"].median()),
            "median behind": float(d["behind"].median()),
        }
    return out


def windows(fund, market, cash, forms, months=None) -> dict:
    """The same readings on every real stretch of the judged length (one start a month; they
    overlap almost completely, so this is a description)."""
    months = months or CFG["power"]["months"]
    p = fund.index.to_period("M")
    firsts = p.unique()[: -months + 1 or None]
    out = {}
    for f in forms:
        e = rules.exposure(market, f).reindex(fund.index).ffill()
        net = rules.book(fund, cash.reindex(fund.index).fillna(0.0), e, UNIT)
        got = [
            reading(measure(fund[k], net[k], months / 12))
            for a in firsts
            for k in [(p >= a) & (p < a + months)]
        ]
        out[f] = {k: got.count(k) / len(got) for k in ("PASS", "NOT SHOWN", "AGAINST")}
        out[f]["starts"] = len(got)
    return out
