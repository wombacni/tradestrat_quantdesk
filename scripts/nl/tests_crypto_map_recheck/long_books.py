"""Long-only books of the finds on daily spot decisions, against the equal weight of their coins'
own size classes: a check of point 4 of the plan's section 6 with own code."""

from __future__ import annotations

import numpy as np
import pandas as pd
from common import WORK
from sides import interval
from sorts import Case
from trend import Days, book, loss, yearly


def held(pick: np.ndarray, m: int) -> np.ndarray:
    w = pick / np.maximum(pick.sum(axis=1), 1)[:, None]
    c = np.vstack([np.zeros((1, w.shape[1])), np.cumsum(w, axis=0)])
    e = np.arange(len(w)) + 1
    return np.maximum(c[e] - c[np.maximum(e - m, 0)], 0) / m


def by_class(d: Days, pick: np.ndarray, m: int) -> np.ndarray:
    own = pick / np.maximum(pick.sum(axis=1), 1)[:, None]
    out = np.zeros(own.shape)
    for g in range(3):
        k = d.use & (d.cls == g)
        out += np.where(k, (own * (d.cls == g)).sum(axis=1)[:, None]
                        / np.maximum(k.sum(axis=1), 1)[:, None], 0)
    c = np.vstack([np.zeros((1, out.shape[1])), np.cumsum(out, axis=0)])
    e = np.arange(len(out)) + 1
    return (c[e] - c[np.maximum(e - m, 0)]) / m


def main() -> None:
    d, out = Days(), []
    for name in ("B1_L_n7d_H28d", "T3_L_filter_n28d_H7d", "K6_L_lottery_H28d"):
        c = Case(name)
        side = c.low if name.startswith("K6") else c.top
        if c.arm is not None:
            side = side & (c.arm == 0)[:, None]
        pick = np.zeros(d.use.shape, bool)
        pick[c.r.day] = side
        w, v = held(pick, c.h), by_class(d, pick, c.h)
        first = int(np.flatnonzero(pick.any(axis=1))[0]) + 2
        like = book(d, v)["gross"][first:]
        for times in (1.0, 2.0):
            net = book(d, w, 2, times)["net"][first:]
            gap = net - like
            lo, hi = interval(gap, 91)
            y = pd.Series(gap, index=d.day[first:]).groupby(d.day[first:].year).mean() * 1e4
            out.append({"cell": name, "cost_times": times, "a_day_bp": gap.mean() * 1e4, "low": lo,
                        "high": hi, "return_a_year": yearly(net), "largest_loss": loss(net),
                        "class_return_a_year": yearly(like), "class_largest_loss": loss(like),
                        **{f"y{k}": x for k, x in y.items()}})
    t = pd.DataFrame(out)
    t.to_csv(WORK / "long_books.csv", index=False)
    print(t.round(3).to_string())


if __name__ == "__main__":
    main()
