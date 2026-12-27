"""Recheck of crypto_engine, step 3: the strongest tests, controls and probes with own measures.

    python scripts/nl/tests_crypto_engine_recheck/tests_own.py d1|h4 [runs of the dealing]
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from measures import (
    BP,
    RESULT,
    WORK,
    Panel,
    blocks_p,
    contrast,
    deals_p,
    mean,
    one_arm,
    paired,
    slices,
)

FAMILY = {"R1": "2020-01-01", "R2": "2020-01-01", "V": "2020-01-01", "G": "2020-01-01"}
RULES = {"h4": ["V_h4_air_above", "V_h4_break_down", "R1_h4_triangle", "R1_h4_hammer",
                "R2_h4_accumulation", "R2_h4_buying", "R2_h4_surge", "G_h4_range", "R1_h4_base"],
         "d1": ["R2_d1_surge", "R1_d1_hammer", "R1_d1_double_bottom", "R2_d1_accumulation",
                "R2_d1_buying", "G_d1_bearish", "R1_d1_base", "V_d1_air_above"]}


def arms(p: Panel, name: str) -> tuple:
    family, _, what = name.split("_", 2)
    if family == "R2":
        return p.shapes(what)
    return (p.group(what) if family == "G" else p.events(what)), None


def shifted(p: Panel, a, b, e, how, runs: int = 200) -> tuple[float, float, np.ndarray]:
    """The same coins at another time: all signals move together by 20 to 200 bars."""
    rng, got = np.random.default_rng(9), []
    for _ in range(runs):
        k = int(rng.integers(20, 200)) * int(rng.choice([-1, 1]))
        x = [None if m is None else np.roll(m, k, axis=0) & p.use for m in (a, b)]
        if how is paired:
            x = [m & p.test[:, None] for m in x]
        got.append(how(p, *x, e)[0] if b is not None else how(p, x[0], e)[0])
    return float(np.mean(got)), float(np.std(got)), np.array(got)


def probes(p: Panel, name: str, how, a, b, make, est: float) -> dict:
    """``make(delay, times)``: the table that is read."""
    e, out = make(1, 1.0), {"test": name, "own": est * BP}

    def read(x, keep=None):
        return (how(p, a, b, x, keep) if b is not None else how(p, a, x, keep))[0] * BP
    out["one bar later"], out["double costs"] = read(make(2, 1.0)), read(make(1, 2.0))
    for g, w in enumerate(("large", "middle", "small")):
        out[w] = read(e, p.cls == g)
    for y in range(2020, 2025):
        if (p.year[a.any(axis=1)] == y).any():
            out[str(y)] = read(e, (p.year == y)[:, None])
    s = np.sign(est)
    left = [read(e, (p.month != m)[:, None]) for m in np.unique(p.month[a.any(axis=1)])]
    out["without the best month"] = min(left, key=lambda v: s * v)
    v = e[a & np.isfinite(e)]
    cut = np.quantile(s * v, 0.99)
    out["without the best 1%"] = read(np.where(a & (s * e > cut), np.nan, e))
    if b is not None:                                  # the other arm loses its best 1% as well
        w = e[b & np.isfinite(e)]
        cut2 = np.quantile(s * w, 0.99)
        out["without the best 1%, both arms"] = read(np.where(
            (a & (s * e > cut)) | (b & (s * e > cut2)), np.nan, e))
    m, sd, got = shifted(p, a, b, e, how)
    out |= {"moved: mean": m * BP, "moved: sd": sd * BP,
            "moved: share as far out": float((s * got >= s * est).mean())}
    return out


def main(size: str, runs: int) -> None:
    p, rows, beside = Panel(size), [], []
    run = pd.read_csv(RESULT / "tests.csv").set_index("test")

    def tell(name, est, ps, extra=None):
        r = run.loc[name]
        rows.append({"test": name, "run": r["estimate"] * BP, "own": est * BP, "run p": r["p"],
                     **ps, "run events": r["events"], "run events, other": r["events_other"],
                     **(extra or {})})
        print({k: round(float(v), 4) if not isinstance(v, str) else v for k, v in rows[-1].items()},
              flush=True)

    for name in RULES[size]:
        a, b = arms(p, name)
        tables = [p.e("eb", 10), p.e("e2", 10)]
        how, kind = (one_arm, "one") if b is None else (contrast, "two")
        x = [how(p, a, t) if b is None else how(p, a, b, t) for t in tables]
        boot = [blocks_p(p, v[1], "2020-01-01") for v in x]
        deal = deals_p(p, kind, [a] if b is None else [a, b], tables, [v[0] for v in x], runs)
        tell(name, x[0][0], {"own p, blocks": max(v[0] for v in boot),
                             "own p, dealt": max(v[0] for v in deal)},
             {"own events": int((a & np.isfinite(tables[0])).sum()),
              "own events, other": 0 if b is None else int((b & np.isfinite(tables[0])).sum()),
              "own error": boot[0][1] * BP, "own e2": x[1][0] * BP})
        beside.append(probes(p, name, how, a, b, lambda d, t, b=b: p.e("eb", 10, d) - (
            (t - 1) * p.trip(10, d) if b is None else 0), x[0][0]))

    for g in ("continuation", "reversal", "range"):
        a, b = p.early(g), p.waiting(g) & p.test[:, None]
        tables = [p.e(k, 10) - p.trip(10) for k in ("e1", "eb")]
        x = [paired(p, a, b, t) for t in tables]
        boot = [blocks_p(p, v[1], "2022-01-01", 1) for v in x]
        deal = deals_p(p, "paired", [a, b], tables, [v[0] for v in x], runs // 4, 1)
        alone = {}
        for w, m in (("early", a), ("waiting", b)):
            for how_ in ("after", "before"):
                t = tables[0] + (p.trip(10) if how_ == "before" else 0)
                v = one_arm(p, m, t)
                alone[f"{w} alone, {how_} costs"] = v[0] * BP
                if how_ == "after":
                    alone[f"{w} alone, error"] = blocks_p(p, v[1], "2022-01-01")[1] * BP
        tell(f"F_{size}_{g}", x[0][0], {"own p, blocks": max(v[0] for v in boot),
                                        "own p, dealt": max(v[0] for v in deal)},
             {"own events": int((a & np.isfinite(tables[0])).sum()),
              "own events, other": int((b & np.isfinite(tables[0])).sum()),
              "own error": boot[0][1] * BP, "own eb": x[1][0] * BP, **alone})
        beside.append(probes(p, f"F_{size}_{g}", paired, a, b, lambda d, t: p.e("e1", 10, d)
                             - p.trip(10, d, t), x[0][0]))
        for k, w in enumerate(("large", "middle", "small")):
            beside[-1][f"early alone after costs, {w}"] = one_arm(p, a, tables[0], p.cls == k
                                                                  )[0] * BP

    pool = p.read & (p.load("length") > 0)
    up = p.forecast("exit_up")
    top = p.best(up, pool)
    ten = (pool & np.isfinite(up)).sum(axis=1) >= 10
    every = pool & np.isfinite(up) & ten[:, None] & p.test[:, None]
    two, blind = (np.load(p.folder / f"two_{k}.npy") for k in ("engine", "engine_minus"))
    books = {f"E2_{size}": (top, None), f"E3_{size}": (top, every),
             f"S_{size}": (p.best(two, pool), p.best(blind, pool))}
    for name, (a, b) in books.items():
        x = [slices(p, a, b, p.e(k, 5)) for k in ("e1", "eb")]
        boot = [blocks_p(p, v[1], "2022-01-01", 1) for v in x]
        gross = slices(p, a, b, p.e("e1", 5), times=0.0)[0]
        gross = (mean(p.e("e1", 5)[p.test], a[p.test]) - (0 if b is None else mean(
            p.e("e1", 5)[p.test], b[p.test]))) if np.isnan(gross) else gross
        tell(name, x[0][0], {"own p, blocks": max(v[0] for v in boot), "own p, dealt": np.nan},
             {"own events": int(np.isfinite(x[0][2]).sum()), "own error": boot[0][1] * BP,
              "own eb": x[1][0] * BP})
        extra = {"test": name, "own": x[0][0] * BP,
                 "double costs": slices(p, a, b, p.e("e1", 5), times=2.0)[0] * BP,
                 "one bar later": slices(p, a, b, p.e("e1", 5, 2))[0] * BP}
        for g, w in enumerate(("large", "middle", "small")):
            k = p.cls == g
            extra[w] = slices(p, a & k, None if b is None else b & k, p.e("e1", 5))[0] * BP
        for y in (2022, 2023, 2024):
            t = p.year[p.test] == y
            extra[str(y)] = float(np.nanmean(x[0][2][t])) * BP
        beside.append(extra)
    pd.DataFrame(rows).to_csv(WORK / f"tests_{size}.csv", index=False)
    pd.DataFrame(beside).to_csv(WORK / f"probes_{size}.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2000)
