"""masters-r12: the sum "price went up AND the hedgers bought", taken apart and held as a book."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r12_door as door
import r12_lab as lab
from r12_w2 import add, panel_slope, show
from r12_w3 import COST, more, ranks


def table() -> pd.DataFrame:
    p = more(add(lab.prepared(lab.panel())))
    p["thin"] = p.good.map(COST.thin) == 1
    p["trend_s"] = p.trend * 100 / p.scale / 12**0.5
    p["curve_s"] = p.curve.clip(-0.05, 0.05) * 100
    p["both"] = ranks(p, "q_s") + ranks(p, "past_s")
    return p


def book(p: pd.DataFrame, by: str, hold: int = 3, share: float = 0.25) -> pd.DataFrame:
    """Daily, in shares of the account: a third renewed each week, one unit long and one short.

    Equal stakes by name; filled at the close of ``entry``; flat at the end of each learning year.
    """
    r = pd.DataFrame({g: door.returns(g) for g in door.LEARN}).sort_index()
    want: dict[pd.Timestamp, pd.Series] = {}
    for _, d in p.dropna(subset=[by, "entry"]).groupby(level=0):
        k = max(round(len(d) * share), 1)
        if len(d) < 2 * k + 1:
            continue
        o = d.sort_values(by).good.tolist()
        w = pd.Series(0.0, index=r.columns)
        w[o[-k:]], w[o[:k]] = 1 / k, -1 / k
        want[d.entry.max()] = w
    w = pd.DataFrame(want).T.sort_index()
    held = w.groupby(w.index.year).transform(lambda s: s.rolling(hold, min_periods=1).sum() / hold)
    pos = held.reindex(r.index).groupby(r.index.year).ffill().fillna(0)
    before = pos.groupby(pos.index.year).shift(1).fillna(0)
    gross = (before * r.fillna(0)).sum(axis=1)
    turn = pos.sub(before).abs()
    cost = (turn * COST.round_trip_bp.reindex(r.columns) / 2e4).sum(axis=1)
    return pd.DataFrame({"gross": gross, "cost": cost, "turn": turn.sum(axis=1)})


def bill(b: pd.DataFrame) -> str:
    def ratio(x: pd.Series) -> float:
        return x.mean() / x.std() * 252**0.5

    n = b.gross - b.cost
    fall = ((1 + n).cumprod() / (1 + n).cumprod().cummax() - 1).min()
    return (
        f"gross {2.52e4 * b.gross.mean():5.1f}% swing {100 * 252**0.5 * b.gross.std():4.1f}% "
        f"ratio {ratio(b.gross):.2f} | cost {2.52e4 * b.cost.mean():4.1f}% "
        f"net {2.52e4 * n.mean():5.1f}% "
        f"ratio {ratio(n):.2f} largest loss {100 * fall:.0f}% turns {252 * b.turn.mean():.0f}"
    )


def main() -> None:
    p = table()
    rest = ["past2_s", "since_s"]
    print("sum of ranks, next 10 and 15 days; then with trend and curve held equal; same rows")
    d = p.dropna(subset=["trend_s", "curve_s"])
    for y in ("d1_10_s", "d1_15_s"):
        print(
            y,
            show(panel_slope(p, y, ["both", *rest])),
            "| rows with trend:",
            show(panel_slope(d, y, ["both", *rest])),
            "| held equal:",
            show(panel_slope(d, y, ["both", *rest, "trend_s", "curve_s"])),
        )
    print("\nconditions")
    for c in ("near", "need", "far", "run", "loss", "wild", "thin"):
        a, b = (panel_slope(p[p[c] == v], "d1_10_s", ["both", *rest]) for v in (True, False))
        print(f"{c:5s} with {show(a)} | without {show(b)}")
    print("\nbooks: long one unit, short one unit (per cent of one unit a year)")
    for nm, q in (("all 16", p), ("without the thin", p[~p.thin])):
        for by in ("both", "q_s", "past_s", "trend_s", "curve_s"):
            print(f"{nm:17s}{by:8s}", bill(book(q, by)))
    b = book(p[~p.thin], "both")
    print("\nby year, without the thin, net %:")
    n = b.gross - b.cost
    print((100 * n.groupby(n.index.year).sum()).round(1).to_dict())
    print("correlation with the book of 60 days' trend and of the curve, daily:")
    o = pd.DataFrame(
        {k: book(p[~p.thin], k).gross for k in ("both", "q_s", "past_s", "trend_s", "curve_s")}
    )
    print(o.corr().round(2).to_string())
    print(
        "weeks:",
        p.index.nunique(),
        "goods a week, not thin:",
        np.median(p[~p.thin].groupby(level=0).size()),
    )


if __name__ == "__main__":
    main()
