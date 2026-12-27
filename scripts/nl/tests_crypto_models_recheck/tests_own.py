"""Recheck of crypto_models, step 2: the 35 tests again with own code (``own.py``).

    python scripts/nl/tests_crypto_models_recheck/tests_own.py <tests.csv of the run>
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from own import (
    HOLDS,
    UNIT,
    WORK,
    Data,
    average,
    costs,
    flat,
    forecasts,
    hold,
    readings,
    spread,
    verdict,
)

MODELS = ("M0", "M1", "M2", "M3")


def books(x: Data, z: dict, h: int) -> dict:
    """model -> (e1, eb after costs, e1, eb before costs, traded, coins held)."""
    k, c = x.at(h), HOLDS.index(h)
    f, use, day = x[f"f{h}"][k], x.use[k], x.day[k]
    e, out = readings(f, use, x.cls[k], x.beta[k]), {}
    for m, own in z.items():
        held = hold(own[k][:, :, c], use, 7 if h == 168 else 1, day)
        paid, traded = costs(held, f, x["hs"][k], 7 if h == 168 else 1, day)
        gross = {n: average(e[n], held) for n in e}
        out[m] = {n: gross[n] - paid for n in e} | {f"{n}_gross": gross[n] for n in e} | {
            "traded": traded, "held": held.sum(axis=1)}
    return out


def main() -> None:
    x = Data()
    run = pd.read_csv(sys.argv[1]).set_index("name")
    z = {s: forecasts(x, s) for s in ("monthly", "yearly")}
    z["quarterly"] = forecasts(x, "quarterly", seeds=(1, 2))
    z["yearly, two seeds"] = forecasts(x, "yearly", seeds=(1, 2))
    rows, all_books = [], {}

    def add(name, series: list, time, kind, more=None):
        got = [verdict(s, time, kind) for s in series]
        worst = max(got, key=lambda r: r["p"])
        rows.append({"name": name, "run": run.loc[name, "estimate"] * 1e4,
                     "own": got[0]["estimate"] * 1e4, "run_p": run.loc[name, "p"],
                     "own_p": worst["p"], "own_eb": got[-1]["estimate"] * 1e4,
                     "low": got[0]["low"] * 1e4, "high": got[0]["high"] * 1e4,
                     "in_set": run.loc[name, "in_set"], **(more or {})})
    for h in HOLDS:
        k, c, kind = x.at(h), HOLDS.index(h), UNIT[h]
        time, use = x.time[k], x.use[k]
        eb = readings(x[f"f{h}"][k], use, x.cls[k], x.beta[k])["eb"]
        for s in z:
            all_books[s, h] = books(x, z[s], h)
        b = all_books["monthly", h]
        for m in MODELS:
            n = flat(z["monthly"][m][k][:, :, c], x.vol[k], x.beta[k], use)
            add(f"spread {m} {h}h", [spread(n, eb)], time, kind)
            add(f"book {m} {h}h", [b[m]["e1"], b[m]["eb"]], time, kind, {
                "before_costs": np.nanmean(b[m]["e1_gross"]) * 1e4,
                "traded": b[m]["traded"].mean(), "held": b[m]["held"].mean()})
            if m != "M0":
                ahead = np.nanmean(b[m]["e1_gross"] - b["M0"]["e1_gross"]) * 1e4
                add(f"beats ridge {m} {h}h", [b[m][n] - b["M0"][n] for n in ("e1", "eb")], time,
                    kind, {"before_costs": ahead})
    k = x.at(24)
    for name, base in (("monthly", "yearly"), ("quarterly", "yearly, two seeds")):
        both = [np.mean([(all_books[name, h][m][n] - all_books[base, h][m][n]) * 24 / h
                         for h in (24, 168) for m in MODELS], axis=0) for n in ("e1", "eb")]
        add(f"{name} minus yearly", both, x.time[k], "month")
    t = pd.DataFrame(rows).set_index("name").loc[run.index]
    t.round(5).to_csv(WORK / "tests_own.csv")
    print(t.round(4).to_string())


if __name__ == "__main__":
    main()
