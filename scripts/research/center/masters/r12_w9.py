"""masters-r12: the scale of the past move from earlier days only, as an account would know it."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r12_door as door
from r12_w3 import ranks
from r12_w4 import bill, book, table


def known_scale(p: pd.DataFrame, span: int = 250, least: int = 60) -> pd.Series:
    """Spread of the last ``span`` open days of the good, ending with the day of the count."""
    out = []
    for g, d in p.groupby("good"):
        s = np.log1p(door.returns(g)).rolling(span, min_periods=least).std() * 5**0.5 * 100
        out.append(
            pd.Series(s.reindex(d.index, method="ffill").to_numpy(), index=[d.index, d.good])
        )
    return pd.concat(out)


def main() -> None:
    p = table()
    q = p[~p.thin].copy()
    s = known_scale(q)
    q["known"] = s.reindex(pd.MultiIndex.from_arrays([q.index, q.good])).to_numpy()
    q["past_k"] = q.past / q.known
    q["sum_k"] = ranks(q, "q_s") + ranks(q, "past_k")
    print("scale of the whole sample", bill(book(q, "both")))
    d = q.dropna(subset=["past_k"])
    print("known scale              ", bill(book(d, "sum_k")))
    print("same weeks, whole sample ", bill(book(d, "both")))
    print("rank agreement", round(q.past_s.corr(q.past_k, method="spearman"), 3), len(q), len(d))


if __name__ == "__main__":
    main()
