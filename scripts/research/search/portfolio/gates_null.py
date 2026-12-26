# ruff: noqa: E501
"""Checks written AFTER the first run of gates_abroad.py (no new rule, so no choice between variants):
1. How much loss does a trend rule save in falls when there is no trend at all? Falls are picked afterwards from high to low, so
   any rule that sells into weakness saves something. Set L with the calendar cut into blocks of 21 sessions and shuffled, the same
   order in all countries (joint falls stay, trends longer than a month go). 60 shuffles; rules, costs and falls as before.
2. The pooled figures without the window 2007-09 for the falls, and developed against emerging countries.
3. One decision day instead of quarters is not looked at abroad."""

import gates_abroad as ga
import lib
import numpy as np
import pandas as pd
from stagger import stagger

EM = {"China", "Brazil", "Mexico", "South Korea", "Taiwan", "India", "Indonesia", "Malaysia", "Israel", "Turkey",
      "chl", "chn", "egy", "grc", "idn", "ind", "isr", "jor", "kor", "lka", "mex", "mys", "pak", "phl", "pol", "rus", "tha", "tur", "twn", "zaf"}


def light(data):
    """Pooled gain, loss saved per fall, mean over countries of the largest loss: rule minus constant share."""
    out = {}
    acc = {g: {"g": [], "s": [], "m": []} for g in ("trend", "turn")}
    for r, rf, _ in data.values():
        b, f = r.iloc[ga.WARM:], rf.iloc[ga.WARM:]
        if len(b) < 2520 - ga.WARM:
            continue
        fs = ga.falls(b)
        for g, s in ga.gate_states(r).items():
            e = stagger(s).loc[b.index]
            net = e * b + (1 - e) * f - e.diff().abs().fillna(0) * ga.BPS / 1e4
            c = lib.blend(b, f, e.mean())
            acc[g]["g"].append((net - c).to_numpy())
            ln, lc = np.log1p(net).cumsum(), np.log1p(c).cumsum()
            acc[g]["s"] += [((ln[lo] - ln[hi]) - (lc[lo] - lc[hi])) * 100 for hi, lo in fs]
            acc[g]["m"].append((lib.max_dd(net) - lib.max_dd(c)) * 100)
    for g, a in acc.items():
        out[g] = (np.concatenate(a["g"]).mean() * 25200, np.mean(a["s"]), np.mean(a["m"]))
    return out


def shuffled(data, rng):
    cal = pd.DatetimeIndex(sorted(set().union(*[r.index for r, _, _ in data.values()])))
    block = np.arange(len(cal)) // 21
    out = {}
    order = rng.permutation(block.max() + 1)
    rank = np.empty(len(order), int)
    rank[order] = np.arange(len(order))
    for c, (r, rf, n) in data.items():
        b = block[cal.get_indexer(r.index)]
        ix = np.lexsort((np.arange(len(b)), rank[b]))
        out[c] = (pd.Series(r.to_numpy()[ix], r.index), pd.Series(rf.to_numpy()[ix], r.index), n)
    return out


if __name__ == "__main__":
    L = ga.local_set()
    real = light(L)
    rng = np.random.default_rng(60)
    sims = [light(shuffled(L, rng)) for _ in range(60)]
    rows = []
    for g in ("trend", "turn"):
        a = np.array([s[g] for s in sims])
        for j, lab in enumerate(("gain, points a year", "loss saved per fall, log points", "largest loss against the constant share, points")):
            q = np.quantile(a[:, j], [.05, .5, .95])
            fig = f"real {real[g][j]:+.2f}, shuffled median {q[1]:+.2f} (5% {q[0]:+.2f}, 95% {q[2]:+.2f}), shuffles at least as good {(a[:, j] >= real[g][j]).mean():.2f}"
            print(g, lab, fig)
            rows.append({"idea": "pf_gates_null", "variant": f"{g}: {lab}", "book": "set L, 60 shuffles", "period": "to 2021", "figure": fig})
    for n, d in (("L", L), ("J", ga.jkp_set())):
        _, day, fall = ga.evaluate(n, d)
        day["w"] = ga.window(day.index)
        for g in ("trend", "turn"):
            z = fall[fall.gate == g].assign(saved=lambda q: q["rule"] - q.const, w=lambda q: ga.window(q.low))
            k = z.groupby("w").saved.agg(["sum", "size"])
            k = k[k.index != 2007]
            fig = ga.fmt(ga.boot(k["sum"], k["size"]))
            print(n, g, "loss saved per fall without 2007-09", fig)
            rows.append({"idea": "pf_gates_null", "variant": f"{g}: loss saved without 2007-09", "book": f"set {n}", "period": "to 2021", "figure": fig})
            for lab, m in (("emerging", day.country.isin(EM)), ("developed", ~day.country.isin(EM))):
                x = day[(day.gate == g) & m]
                k = x.groupby("w").gain.agg(["sum", "size"])
                fig = ga.fmt(ga.boot(k["sum"] * 25200, k["size"])) + f"; {x.country.nunique()} countries"
                print(n, g, lab, "gain", fig)
                rows.append({"idea": "pf_gates_null", "variant": f"{g}: gain {lab}", "book": f"set {n}", "period": "to 2021", "figure": fig})
    lib.log_trial(rows)
