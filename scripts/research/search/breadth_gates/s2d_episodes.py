# ruff: noqa: E501
"""No new look: the loss saved per fall of s2_gates (read from trials.csv) summed within separate episodes (2001-03, 2007-09,
2010, 2011, 2018, 2020: the 10 "falls" of the 2001-21 index are six), with a bootstrap over the six. Log points."""

import ast

import bg
import numpy as np
import pandas as pd

EP = [0, 0, 0, 0, 1, 1, 2, 3, 4, 5]


def main():
    rng = np.random.default_rng(5)
    d = pd.read_csv(bg.HERE / "trials.csv")
    d = d[d.variant.str.contains(", book SPY") & ~d.variant.str.contains("VIX3M")].drop_duplicates("variant")
    for r in d.itertuples():
        o = ast.literal_eval(r.figure.replace("np.float64(", "").replace("),", ","))
        if len(o["saved_falls"]) != 10:
            continue
        s = np.bincount(EP, o["saved_falls"])
        q = np.quantile(s[rng.integers(0, 6, (20000, 6))].mean(1), [0.025, 0.975])
        print(f"{r.variant:45s} per episode {s.mean():.1f} ({q[0]:.0f} to {q[1]:.0f}), helped {int((s > 0).sum())}/6, {s.astype(int).tolist()}")


if __name__ == "__main__":
    main()
