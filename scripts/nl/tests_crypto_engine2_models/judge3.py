"""What counts: the claims about forecasts, the three money tests, one false-discovery set.

A forecast claim compares the log loss of a model, event by event, with that of the usual share, of
the figure of geometry (its level set on patterns), of the same model given the bare shape, of an
impulse with a pause that holds no pattern, and of the last two added up. Months are drawn anew,
because coins move together and patterns overlap. The largest of the five p counts.

"The network is better" asks for two things at once, over regression and over trees: a smaller log
loss, and more gained beyond its own bare shape than they gain beyond theirs. A network reads the
geometry of a chart better than 45 figures tell it, on made-up markets without any effect too; that
alone is no foresight. And it counts only where the network's own claim is won (ruling N9: a lead
over something that knows nothing is no lead).
"""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pandas as pd
from tests_crypto_engine2 import judge2 as jg
from tests_crypto_engine2.panel import Panel4

from crypto_base import stats  # isort: skip

from .events import KINDS
from .models import NAMES, Forecasts, log_loss
from .settings import BASE, CONFIG, YEARS

WON, LEAST, MONEY = CONFIG["won"], CONFIG["least"], CONFIG["money"]
AGAINST = ("base", "shape", "bare", "pause", "both")
SIMPLE = tuple(n for n in NAMES if n != "network")
FORECASTS = tuple(f"{k}: {n}" for k in KINDS for n in NAMES)
LEADS = tuple(f"{k}: network over the simple ones" for k in KINDS)
TESTS = (*FORECASTS, *LEADS, *MONEY["tests"])


def drawn(d: np.ndarray, month: np.ndarray, draws: int, seed: int = 1) -> tuple[float, np.ndarray]:
    """(mean over events, means over months drawn anew less that mean)."""
    who, k = np.unique(month, return_inverse=True)
    n, s = np.bincount(k).astype(float), np.bincount(k, weights=d)
    m = s.sum() / n.sum()
    rng = np.random.default_rng([seed, len(who)])
    out = np.empty(draws)
    for a in range(0, draws, 1000):
        pick = rng.integers(0, len(who), (min(1000, draws - a), len(who)))
        out[a: a + 1000] = s[pick].sum(1) / n[pick].sum(1) - m
    return float(m), out


def above(d: np.ndarray, month: np.ndarray, draws: int) -> dict:
    """One-sided p for "above zero", with a 95% interval."""
    ok = np.isfinite(d)
    d, month = d[ok], month[ok]
    if len(d) < LEAST["cases"] or len(np.unique(month)) < LEAST["months"]:
        return {"gap": float(d.mean()) if len(d) else np.nan, "p": 1.0, "low": np.nan,
                "high": np.nan, "error": np.nan, "enough": False}
    m, x = drawn(d, month, draws)
    lo, hi = np.quantile(x, [0.025, 0.975])
    return {"gap": m, "p": (1 + int((x >= m).sum())) / (1 + draws), "low": m - hi, "high": m - lo,
            "error": float(x.std()), "enough": True}


# ----------------------------------------------------------------------------------- forecasts
def column(model: str, role: str) -> str:
    return "p base" if role == "base" else f"p {model} {role}"


def gain(f: pd.DataFrame, better: str, worse: str) -> np.ndarray:
    """Log loss saved, event by event."""
    y = f["y"].to_numpy(float)
    return log_loss(f[worse].to_numpy(float), y) - log_loss(f[better].to_numpy(float), y)


def surest(f: pd.DataFrame, p: str, share: float = 0.1) -> np.ndarray:
    """The tenth of the events with the highest confidence, whichever way it points."""
    c = np.abs(f[p].to_numpy(float) - f["p base"].to_numpy(float))
    k = max(1, int(share * len(c)))
    return c >= np.sort(c)[-k]


def hits(f: pd.DataFrame, p: str) -> tuple[float, float]:
    """In the surest tenth: (share of right calls, what the figure of geometry expects there)."""
    top = surest(f, p)
    g = f[top]
    up = (g[p] >= g["p base"]).to_numpy()
    y, q = g["y"].to_numpy(float), g[p.replace(" own", " shape")].to_numpy(float)
    return float(np.where(up, y, 1 - y).mean()), float(np.where(up, q, 1 - q).mean())


def forecast_row(f: pd.DataFrame, kind: str, model: str, draws: int) -> dict:
    g = f[f["kind"] == kind] if len(f) else f
    r = {"test": f"{kind}: {model}", "tier": "forecast", "cases": len(g)}
    if not len(g):
        return r | {"p": 1.0, "estimate": np.nan, "steady": False, "enough": False}
    month, own = g["month"].to_numpy(int), column(model, "own")
    got = {}
    for k in AGAINST:
        got[k] = above(gain(g, own, column(model, k)), month, draws)
        r |= {f"over {k}: {a}": got[k][a] for a in ("gap", "low", "high", "p")}
    y, p, b = (g[k].to_numpy(float) for k in ("y", own, "p base"))
    right, expected = hits(g, own)
    d = np.min([gain(g, own, column(model, k)) for k in AGAINST], axis=0)
    least = min(got, key=lambda k: got[k]["gap"])
    lead = gain(g, own, column(model, least))
    years = [float(lead[g["year"].to_numpy() == v].mean()) if (g["year"] == v).any() else np.nan
             for v in YEARS]
    classes = [float(lead[g["cls"].to_numpy() == v].mean()) if (g["cls"] == v).any() else np.nan
               for v in range(3)]
    r |= {"estimate": got[least]["gap"], "weakest": least, "p": max(v["p"] for v in got.values()),
          "error": max((v["error"] for v in got.values()), default=np.nan),
          "enough": all(v["enough"] for v in got.values()),
          "log_loss": float(log_loss(p, y).mean()),
          "brier": float(((p - y) ** 2).mean()), "brier_base": float(((b - y) ** 2).mean()),
          "usual_share": float(y.mean()), "surest_right": right, "surest_by_geometry": expected,
          "years": sum(v > 0 for v in years), "classes": sum(v > 0 for v in classes),
          "worst_everywhere": float(d.mean())}
    r |= {f"year_{v}": x for v, x in zip(YEARS, years, strict=True)}
    r |= {f"class_{v}": x for v, x in zip(BASE["classes"]["names"], classes, strict=True)}
    r["steady"] = bool(r["estimate"] >= WON["gain"] and right - expected >= WON["points"]
                       and r["years"] >= WON["years"] and r["classes"] >= WON["classes"])
    return r


def lead_row(f: pd.DataFrame, kind: str, draws: int) -> dict:
    g = f[f["kind"] == kind] if len(f) else f
    r = {"test": f"{kind}: network over the simple ones", "tier": "lead", "cases": len(g)}
    if not len(g):
        return r | {"p": 1.0, "estimate": np.nan, "steady": False, "enough": False}
    beyond = {n: gain(g, column(n, "own"), column(n, "bare")) for n in ("network", *SIMPLE)}
    leads = {k: gain(g, column("network", "own"), column(k, "own")) for k in SIMPLE} | {
        f"{k}, beyond the shape": beyond["network"] - beyond[k] for k in SIMPLE}
    got = {k: above(v, g["month"].to_numpy(int), draws) for k, v in leads.items()}
    for k, v in got.items():
        r |= {f"over {k}: {a}": v[a] for a in ("gap", "low", "high", "p")}
    least = min(got, key=lambda k: got[k]["gap"])
    lead = leads[least]
    years = [float(lead[g["year"].to_numpy() == v].mean()) if (g["year"] == v).any() else np.nan
             for v in YEARS]
    return r | {"estimate": got[least]["gap"], "weakest": least,
                "p": max(v["p"] for v in got.values()),
                "error": max(v["error"] for v in got.values()),
                "enough": all(v["enough"] for v in got.values()),
                "years": sum(v > 0 for v in years),
                "steady": bool(sum(v > 0 for v in years) >= WON["years"]
                               and got[least]["gap"] >= WON["gain"] / 2)}


# --------------------------------------------------------------------------------------- money
def signals(f: pd.DataFrame, name: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(what is bought; the other events of the kind on the same side, which the model leaves; what
    the same kind of model would buy that knows the shape and the impulse alone). A way or a
    completed pattern is bought only if it points upward."""
    c = MONEY["tests"][name]
    if not len(f):
        return f, f, f
    g = f[f["kind"] == c["event"]]
    if c["event"] == "way":
        # the model speaks of the impulse's way; a rise is that way after a rise, the other way
        # after a fall
        side = np.ones(len(g), dtype=bool)
        surer, plain = (np.where(g["o"] > 0, g[f"{k}top"], g[f"{k}low"]).astype(bool)
                        for k in ("", "plain "))
    else:
        side = (g["expects" if c["event"] == "complete" else "o"] > 0).to_numpy()
        surer, plain = (g[f"{k}top"].to_numpy(bool) for k in ("", "plain "))
    return g[side & surer], g[side & ~surer], g[side & plain]


def money(p: Panel4, f: pd.DataFrame) -> dict:
    out = {}
    for name in MONEY["tests"]:
        three = []
        for g in signals(f, name):
            if not len(g):
                three.append(jg.trades(p, [], [], MONEY["hold"]))
                continue
            row, i = g["row"].to_numpy(int), g["i"].to_numpy(int)
            some = jg.quiet(row, i, MONEY["hold"]) & p.pool[row, i]
            three.append(jg.trades(p, row[some], i[some], MONEY["hold"]))
        out[name] = tuple(three)
    return out


def money_row(name: str, three: tuple, weeks: int, draws: int) -> dict:
    """Above zero after costs; before costs above the patterns it leaves, and above what the model
    that knows only shape and impulse would have bought: a rise that goes on by itself is no gain
    from a pattern. The largest p counts, over both readings."""
    a, b, plain = three
    r = {"test": name, "tier": "money", "cases": len(a.row)}
    if not len(a.row):
        return r | {"p": 1.0, "estimate": np.nan, "steady": False, "enough": False}
    one, two = (SimpleNamespace(money={name: (a, x)}, weeks=weeks) for x in (b, plain))

    def of(only=None):
        more = {f"{k} plain picks": v for k, v in jg.paid(two, name, only).items()
                if k.endswith("over comparison")}
        return jg.paid(one, name, only) | more
    got = of()
    ps = {k: g.p(draws) for k, g in got.items()}
    years = [of(jg.of_year(v))["e1 after costs"].value for v in YEARS]
    classes = [of(jg.of_class(v))["e1 after costs"].value for v in range(3)]
    for k, g in got.items():
        r |= {f"{k}: gap": g.value, f"{k}: p": ps[k]["p"]}
    after = got["e1 over comparison"].value - (np.nanmean(a.cost) - np.nanmean(b.cost)
                                               if len(b.cost) else np.nan)
    return r | {"estimate": got["e1 after costs"].value, "p": max(v["p"] for v in ps.values()),
                "error": max(v["error"] for v in ps.values()),
                "enough": all(g.enough for g in got.values()),
                "before_costs": jg.arm(a.value["e1"], a.week, weeks).mean,
                "cost_a_case": float(np.nanmean(a.cost)), "over_comparison_after_costs": after,
                "years": sum(v > 0 for v in years), "classes": sum(v > 0 for v in classes),
                "steady": bool(sum(v > 0 for v in years) >= WON["years"] and after > 0
                               and sum(v > 0 for v in classes) >= WON["classes"])}


# ----------------------------------------------------------------------------------- all of it
def table(fc: Forecasts, trades: dict, weeks: int, draws: int) -> pd.DataFrame:
    f = fc.f
    rows = [forecast_row(f, k, n, draws) for k in KINDS for n in NAMES]
    rows += [lead_row(f, k, draws) for k in KINDS]
    rows += [money_row(n, trades[n], weeks, draws) for n in MONEY["tests"]]
    return verdicts(pd.DataFrame(rows))


def verdicts(t: pd.DataFrame) -> pd.DataFrame:
    """One set over all fifteen tests; a money test must hold among the three as well."""
    t = t.copy()
    p = t["p"].to_numpy(float)
    if np.isnan(p).any() or list(t["test"]) != list(TESTS):
        raise SystemExit("a test or a p-value is missing")
    inside = stats.benjamini_hochberg(p, CONFIG["fdr"])
    own = (t["tier"] == "money").to_numpy()
    three = np.zeros(len(t), dtype=bool)
    three[own] = stats.benjamini_hochberg(p[own], CONFIG["fdr"])
    t["in_set"] = inside & (~own | three)
    words = {}
    for r in t.to_dict("records"):
        few = not r["enough"]
        v = "too few cases" if few else "not shown" if not r["in_set"] else (
            "in the set, not steady" if not r["steady"] else
            "to the book" if r["tier"] == "money" else "won")
        if r["tier"] == "lead" and v == "won":
            kind = r["test"].split(":")[0]
            if words[f"{kind}: network"] != "won":
                v = "does not count: the network's own claim is not won"
        words[r["test"]] = v
    t["verdict"] = t["test"].map(words)
    return t


def engine_model(t: pd.DataFrame) -> dict:
    """Which model the engine keeps for each question: a network only where it is better by more
    than chance, else the simpler of those that hold; none where nothing holds."""
    v, e = (dict(zip(t["test"], t[k], strict=True)) for k in ("verdict", "log_loss"))
    out = {}
    for k in KINDS:
        if v[f"{k}: network over the simple ones"] == "won":
            out[k] = "network"
            continue
        good = [n for n in SIMPLE if v[f"{k}: {n}"] == "won"]
        out[k] = min(good, key=lambda n: e[f"{k}: {n}"]) if good else "none"
    return out


def reliability(f: pd.DataFrame, bins: int = 10) -> pd.DataFrame:
    """What was said and what came, by tenths of each model's probabilities."""
    rows = []
    for k in KINDS if len(f) else ():
        g = f[f["kind"] == k]
        for n in NAMES:
            for role in ("own", "geometry"):
                p = g[f"p {n} {role}"].to_numpy(float)
                order = np.argsort(p, kind="stable")
                for j, part in enumerate(np.array_split(order, bins)):
                    if len(part):
                        rows.append({"kind": k, "model": n, "role": role, "tenth": j + 1,
                                     "events": len(part), "said": p[part].mean(),
                                     "came": g["y"].to_numpy(float)[part].mean()})
    return pd.DataFrame(rows, columns=["kind", "model", "role", "tenth", "events", "said", "came"])
