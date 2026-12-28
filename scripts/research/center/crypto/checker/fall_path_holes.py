# ruff: noqa: E501, E731, B905, I001, F401
"""Checker, crypto-r01: 5-minute bars missing inside the holding time of a case (existence only,
no price), and cases on the day after the exchange's empty hour. No return of the rule."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from fall_cases import DAYS, DEV, Data, cases, tables

warnings.simplefilter("ignore")


def main():
    d = Data()
    fine = list(pd.read_json(DEV / "um_5/done.json", typ="series")["names"])
    at = {n: k for k, n in enumerate(fine)}
    c5 = np.load(DEV / "um_5/close.npy", mmap_mode="r")
    who, fall, _ = tables(d)
    union = np.zeros(d.c.shape, bool)
    for n in DAYS:
        for dep in (0.2, 0.3):
            union |= cases(d, fall[n], dep)
    paths = with_hole = bars = 0
    biggest = []
    for k, i in zip(*np.nonzero(union)):
        first = k * 288 + 12                       # first bar after 01:00 of the decision day
        stop = min(first + 6 * 288, c5.shape[1])
        if first >= stop:
            continue
        x = np.isfinite(np.asarray(c5[at[d.um.coin[i]], first:stop]))
        if not x.any():
            continue
        last = len(x) - np.argmax(x[::-1])         # a contract that ends is not a hole
        miss = int((~x[:last]).sum())
        paths += 1
        with_hole += miss > 0
        bars += miss
        if miss > 12:
            biggest.append((d.um.coin[i].split("/")[0], str(d.date(k).date()), miss))
    print(f"coin-days with a path {paths} | with a missing 5-minute bar inside 6 days {with_hole} "
          f"| missing bars {bars} | more than an hour: {biggest[:10]}")


if __name__ == "__main__":
    main()
