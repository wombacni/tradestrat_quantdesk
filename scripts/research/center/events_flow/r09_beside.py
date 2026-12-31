"""events_flow-r09, after the one run: the head's extra figure, deciding nothing.

The same fit again (fixed seeds, so the same guesses; stops if a score differs from learn.json),
the guesses kept in the store, and the coins that were never in the fit looked at alone. They are
too few on a day for a daily correlation of their own, so the rests are taken on the whole day
with all coins, and then the correlation is pooled over the coin-days of the new ones; beside it
the same pooled figure for the coins with days in the fit.
"""

import json

import numpy as np
import pandas as pd
import r09_learn as le
import r09_state as s
from r09_inputs import TRAITS


def main() -> None:
    kept = json.loads((s.OUT / "learn.json").read_text())
    x = pd.read_parquet(s.OUT / "inputs.parquet")
    c = le.frame(pd.read_parquet(s.OUT / "state.parquet"), x)
    c["guess"] = le.unseen(c, [k for k in x.columns if k not in TRAITS], le.Trees)
    j = c[(c.n >= s.LEAST) & (c.n0 >= s.LEAST_HALF) & (c.n1 >= s.LEAST_HALF)]
    j = j[j.groupby("d").uw.transform("size") >= s.LEAST_COINS].copy()
    r, d = j[le.RET].to_numpy(float), j.d.to_numpy()
    j["true_rest"], j["guess_rest"] = (s.rest(j[k].to_numpy(), r, d) for k in ("uw", "guess"))
    for name, w in (("fit months", j.d <= le.SPLIT), ("last months", j.d > le.SPLIT)):
        z = j[w]
        m = s.by_day(z.true_rest.to_numpy(), z.guess_rest.to_numpy(), z.d.to_numpy()).mean()
        old = kept["score"]["learner (trees)"][name]["mean"]
        if not np.isclose(m, old, atol=1e-9):
            raise SystemExit(f"{name}: {m} is not the {old} of the run")
    j.to_parquet(s.OUT / "guesses.parquet")
    late, seen = j[j.d > le.SPLIT], set(c.coin[c.d <= le.SPLIT])
    for name, w in (
        ("new coins", ~late.coin.isin(seen)),
        ("coins with days in the fit", late.coin.isin(seen)),
    ):
        z = late[w]
        print(
            f"{name}: {z.coin.nunique()} coins, {len(z)} coin-days, {z.d.nunique()} days,", end=" "
        )
        print(f"pooled correlation of the rests {z.true_rest.corr(z.guess_rest):.3f}")
        print(
            z.groupby("coin")
            .agg(days=("d", "size"), true=("true_rest", "mean"), guess=("guess_rest", "mean"))
            .round(2)
        )


if __name__ == "__main__":
    main()
