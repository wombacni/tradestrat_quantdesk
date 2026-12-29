# ruff: noqa: E501
"""Chance of the read of cr_new_perp_short at a one-sided 5% and 10%, drawn from the new coins of 2023 and 2024 only, centred by year. Usage: r02_power_level.py <centred.pkl>"""

import pickle
import sys

import numpy as np
from r02_power import draw, p_ok, weeks


def main() -> None:
    n = pickle.load(open(sys.argv[1], "rb"))["new"]
    n = n[(n.y >= 2023) & (n.kind == "new")].copy()
    n["hedged"] -= n.groupby("y")["hedged"].transform("mean")
    w = weeks(n, ["hedged"])
    for f in (1.0, 1.25):
        for gross in (0.039, 0.0195, 0.0038, 0.0):
            z = np.zeros(2)
            for _ in range(4000):
                y, g = draw(w, 265)
                x = y[:, 0] * f + gross - 0.0038
                z += [p_ok(x, g), p_ok(x, g, 1.282)]
            print(f"scatter {f}: before costs {gross:.2%}: read at 5% {z[0] / 40:.0f}, at 10% {z[1] / 40:.0f}")


if __name__ == "__main__":
    main()
