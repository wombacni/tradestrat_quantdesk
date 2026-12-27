"""Step 11, after the table was seen: is "valid detections follow through more often" an artefact?

    python scripts/nl/tests_crypto_engine2/audit/hint.py

For all chart patterns, channels, and the shapes between lines: hit minus base, valid minus the
rest, by year, by side, without the largest rule; and against 2,000 draws in which the word "valid"
is dealt again among detections of the same rule, bar size and month (so that neither the rule, nor
the month, nor the market's direction in it can make the difference). The same on the return
against the size class.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

NL = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NL), str(NL / "data"), str(NL.parents[1])]
from tests_crypto_engine2.audit.after import FAMILIES, Readings  # noqa: E402
from tests_crypto_engine2.audit.data import FOLDER, SEED, TWIN  # noqa: E402

DRAWS = 2000


def drawn(v: np.ndarray, good: np.ndarray, cell: np.ndarray, rng) -> tuple[float, float]:
    """(difference inside cells, two-sided p). A cell without both kinds says nothing."""
    order = np.argsort(cell, kind="stable")
    v, good, cell = v[order], good[order], cell[order]
    _, start, inv, size = np.unique(cell, return_index=True, return_inverse=True,
                                    return_counts=True)
    many = np.bincount(inv, weights=good)
    use = (many > 0) & (many < size)
    weight = np.where(use, many * (size - many) / size, 0.0)      # of a difference of two means
    total = np.bincount(inv, weights=v)

    def one(g):
        a = np.bincount(inv, weights=v * g)
        with np.errstate(invalid="ignore", divide="ignore"):
            d = np.where(use, a / many - (total - a) / (size - many), 0.0)
        return (d * weight).sum() / weight.sum()
    real, place = one(good), np.arange(len(v)) - start[inv]
    out = []
    for _ in range(DRAWS):
        rank = np.lexsort((rng.random(len(v)), inv))
        g = np.empty(len(v))
        g[rank] = place < many[inv]
        out.append(one(g))
    out = np.array(out)
    return real, float((1 + (np.abs(out - out.mean()) >= abs(real - out.mean())).sum())
                       / (1 + DRAWS))


if __name__ == "__main__":
    rng, rows = np.random.default_rng(SEED), []
    for size in ("d1", "h4"):
        p = Readings(size)
        f = pd.read_parquet(FOLDER / f"read_{size}.parquet")
        for name in ("all chart patterns", "channels", "triangles, wedges, rectangles, bases"):
            x = f[f["rule"].isin(FAMILIES[name])].reset_index(drop=True)
            t, i = x["t"].to_numpy(), x["i"].to_numpy()
            side = np.where(x["rule"].isin(list(TWIN)), -1, 1)
            hit = side * (p.hit[t, i] - p.base[t, i])
            bp = 1e4 * side * p.rel[t, i]
            month = p.p.days.year.to_numpy()[t] * 12 + p.p.days.month.to_numpy()[t]
            cell = pd.factorize(x["rule"] + "_" + month.astype(str))[0]
            good = (x["code"] == "valid").to_numpy()

            def cut(m, v, good=good, cell=cell):
                k = m & np.isfinite(v)
                return drawn(v[k], good[k].astype(float), cell[k], rng)
            every = np.ones(len(x), dtype=bool)
            big = x["rule"].value_counts().index[0]
            parts = {"all": every, "up": side > 0, "down": side < 0,
                     f"without {big}": (x["rule"] != big).to_numpy(),
                     **{str(y): (x["year"] == y).to_numpy() for y in range(2020, 2025)}}
            for word, m in parts.items():
                d, q = cut(m, hit)
                e, r = cut(m, bp)
                rows.append({"size": size, "family": name, "part": word, "n": int(m.sum()),
                             "valid": int((good & m).sum()), "hit": d, "p_hit": q, "bp": e,
                             "p_bp": r})
    f = pd.DataFrame(rows)
    f.to_csv(FOLDER / "hint.csv", index=False)
    print(f.round(3).to_string())
