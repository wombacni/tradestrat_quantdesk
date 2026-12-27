"""Recheck of crypto_engine, step 4: does anything known at bar t use a later bar?

``charts_own.py`` cut the charts twice: once as they are, once with every price and volume after
15 June 2023 replaced by noise. Whatever stood before that moment must be the same in both. Then
the forecasts of the run's own explanation records are compared with the recomputed ones, and the
windows of all signals are searched for changes of a coin's unit.

    python scripts/nl/tests_crypto_engine_recheck/lookahead.py
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
from charts_own import TABLES, WORK, coins
from forecasts import days

CUT = pd.Timestamp("2023-06-15")
RECORDS = TABLES.parents[1] / "crypto_engine" / "explain"


def same(size: str) -> None:
    a, b = WORK / size, WORK / f"{size}_noise"
    n = int(days(size, len(np.load(a / "use.npy", mmap_mode="r"))).searchsorted(CUT, side="right"))
    differ, looked, changed_after = {}, 0, 0
    for f in sorted(a.glob("*.npy")):
        if f.stem.startswith("two_") or not (b / f.name).exists():
            continue
        x, y = (np.load(d / f.name, mmap_mode="r") for d in (a, b))
        bad = 0
        first = 0 if not f.stem.startswith("z_") else int(days(size, len(x)).searchsorted(
            pd.Timestamp("2023-06-01")))
        for s in range(first, n, 1000):
            p, q = np.array(x[s: min(s + 1000, n)]), np.array(y[s: min(s + 1000, n)])
            bad += int((~((p == q) | ((p != p) & (q != q)))).sum())
            looked += p.size
        p, q = np.array(x[n: n + 200]), np.array(y[n: n + 200])
        changed_after += int((~((p == q) | ((p != p) & (q != q)))).any())
        if bad:
            differ[f.stem] = bad
    print(size, f"rows to {CUT:%Y-%m-%d}: {n}; {looked:,} values compared, different: "
          f"{differ or 'none'}; tables that differ after the cut: {changed_after}")


def against_records(size: str) -> None:
    cols, names, _ = coins()
    names = ["-".join([x.split("/")[0], *([] if x.split("/")[2] == "0" else [x.split("/")[2]])])
             for x in names]
    z = np.load(WORK / size / "z_engine.npy", mmap_mode="r")
    blind = np.load(WORK / size / "z_engine_minus.npy", mmap_mode="r")
    out = np.load(WORK / "outputs.npy").tolist()
    d, off, off2, built, n = days(size, len(z)), [], [], [], 0
    for e in json.loads((RECORDS / "index.json").read_text()):
        if e["size"] != size:
            continue
        r = json.loads((RECORDS / "records" / f"{e['id']}.json").read_text())
        t, i, n = d.get_loc(pd.Timestamp(e["day"])), names.index(e["stock"]), n + 1
        for part, table, to in (("engine", z, off), ("without_balance", blind, off2)):
            to += [table[t, i, out.index(f"exit_{k}")] - v for k, v in r[part]["exit"].items()]
            to += [table[t, i, out.index(f"{k}_10")] - v["10"]
                   for k, v in r[part]["formation"].items()]
        built += [z[t - 20 + k, i, out.index("exit_up")] - v
                  for k, v in enumerate(r["build_up"]["exit_up"]) if v is not None]
    for word, x in (("engine", off), ("without balance", off2), ("build-up", built)):
        x = np.abs(np.array(x, float))
        print(f"{size}: {n} records, {word}: {len(x)} forecasts, largest difference "
              f"{np.nanmax(x):.4f}, missing {int(np.isnan(x).sum())}")


def units(size: str) -> None:
    """Price jumps beyond threefold from one trade to the next in windows of 120 bars to a used
    coin-bar, and coins of the swap list in them."""
    c = np.load(WORK / size / "close.npy").astype(float)
    use, names = np.load(WORK / size / "use.npy"), coins()[1]
    d = days(size, len(c))
    last = pd.DataFrame(c).ffill().shift(1).to_numpy()
    with np.errstate(all="ignore"):
        jump = np.abs(np.log(c / last)) > np.log(3)
    for t, i in zip(*np.nonzero(jump), strict=True):
        seen = use[t: t + 120, i].any()
        print(size, f"jump beyond threefold: {names[i]} {d[t]}, inside a used window: {seen}")
    for case in json.loads((TABLES / "swaps.json").read_text())["cases"]:
        a, b = (np.flatnonzero(names == case[k]) for k in ("coin", "new"))
        on = [d[np.isfinite(c[:, x[0]])] for x in (a, b) if len(x)]
        first = [d[use[:, x[0]]].min() for x in (a, b) if len(x) and use[:, x[0]].any()]
        print(size, case["coin"], "swap; own columns that are ever eligible:", len(a) + len(b),
              "bars span", [(str(x.min())[:16], str(x.max())[:16]) for x in on],
              "first eligible", [str(x)[:16] for x in first])


if __name__ == "__main__":
    for s in ("d1", "h4"):
        same(s)
        units(s)
        against_records(s)
