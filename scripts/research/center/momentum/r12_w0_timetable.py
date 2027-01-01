"""momentum-r12 workshop, step F: the timetable, one account never lent, every position fully paid.

Parts, hours and line stand on the round page, section 4 F, written before the run. Learning part
only, 2011 on. A day's result is the sum of its legs after cost, in per cent of a fixed account.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r12_lab import FRA, NY, against_dollar, costs, look, window
from r12_w0_second import HOME, D, from_before
from r12_w0_shares import SHARES, day

PART = {"JPXJPY": 0.5, "AUXAUD": 0.5, "ETXEUR": 0.5, "EURUSD": 0.25, "USDCHF": 0.25, "BCOUSD": 0.5}


def brent() -> tuple[pd.Series, pd.Series]:
    """Half hour to 14:30 in the direction of the day so far, and whether that move was large."""
    so_far = from_before("BCOUSD", "14:30", "13:55", NY)
    run = window(["BCOUSD"], ("14:00", NY), ("14:30", NY), D)["BCOUSD"]
    size = so_far.abs()
    return np.sign(so_far) * run, size > size.expanding(40).median().shift(1)


def legs(averaged: bool = False) -> pd.DataFrame:
    """Return of each leg before cost, bp of its own position, missing where it was not traded."""
    out = {}
    for n in SHARES:
        grid = (
            [(0, 0)]
            if not averaged
            else [(s, e) for s in (0, 15, 30, 45, 60) for e in (-60, -45, -30, -15, 0)]
        )
        out[n] = pd.concat([day(n, s, e) for s, e in grid], axis=1).mean(axis=1, skipna=False)
    grid = [("11:00", "14:15")]
    if averaged:
        grid = [(a, b) for a in ("10:30", "11:00", "11:30") for b in ("13:45", "14:15", "14:45")]
    for n in ("EURUSD", "USDCHF"):
        w = [-against_dollar(window([n], (a, FRA), (b, FRA), D))[n] for a, b in grid]
        out[n] = pd.concat(w, axis=1).mean(axis=1, skipna=False)
    out["BCOUSD"] = brent()[0]
    return pd.DataFrame(out)


def account(table: pd.DataFrame, cost: pd.Series) -> pd.Series:
    """Per cent of the account a day; days without any price are left out."""
    net = (table - cost[table.columns]) * pd.Series(PART)[table.columns]
    return net.sum(axis=1, min_count=1).dropna() / 100


def figures(x: pd.Series) -> dict:
    years = len(x) / 252
    curve = x.cumsum()
    return {
        "a year": x.sum() / years,
        "swing": x.std() * np.sqrt(252),
        "ratio": x.mean() / x.std() * np.sqrt(252),
        "largest loss": (curve - curve.cummax()).min(),
        "t": x.mean() / x.std() * np.sqrt(len(x)),
    }


def show(what: str, x: pd.Series) -> None:
    late = x[x.index.year > 2013]
    text = "; ".join(
        f"{k}: " + ", ".join(f"{a} {b:.2f}" for a, b in figures(y).items())
        for k, y in (("all", x), ("after 2013", late))
    )
    print(f"\n{what}\n   {text}")
    print("   ", " ".join(f"{y} {v:+.1f}" for y, v in x.groupby(x.index.year).sum().items()))
    look("timetable", what, "six legs", text, unit="% a year")


def main() -> None:
    price = costs()
    run, large = brent()
    for k, x in (("larger half", run.where(large)), ("smaller half", run.where(~large))):
        for p, y in (("all", x), ("after 2013", x[x.index.year > 2013])):
            y = y.dropna()
            text = f"{y.mean():.2f} (t {y.mean() / y.std() * np.sqrt(len(y)):.1f}, {len(y)} days)"
            days = sum(x.index.year > (2013 if p != "all" else 0))
            year = (y - 3.2).sum() / days * 2.52
            print(f"Brent after the {k}, {p}: {text}, sum a year after cost {year:.2f}%")
            if p == "all":
                look("timetable", f"Brent after the {k} of days", "BCO", text)
    table = legs()
    if "--large" in sys.argv:
        table["BCOUSD"] = table.BCOUSD.where(large)
    print("\nlegs, after cost, after 2013, % of the account a year")
    late = table[table.index.year > 2013]
    net = (late - price.round_trip_bp[late.columns]) * pd.Series(PART)
    print((net.sum() / len(late) * 2.52).round(2).to_string())
    print("how the legs move together")
    print(net.corr().round(2).to_string())
    base = account(table, price.round_trip_bp)
    show("timetable, middle cost", base)
    show("timetable, dearer cost", account(table, price.upper_round_trip_bp))
    left = {y: figures(base[base.index.year != y])["a year"] for y in sorted(set(base.index.year))}
    print("\nwithout one year:", {y: round(v, 2) for y, v in left.items()})
    look(
        "timetable",
        "without one year in turn",
        "six legs",
        f"lowest {min(left.values()):.2f}",
        unit="% a year",
    )
    wide = legs(averaged=True)
    wide["BCOUSD"] = table.BCOUSD
    show("timetable, averaged hours", account(wide, price.round_trip_bp))
    held = {n: from_before(n, HOME[n][2], HOME[n][2], HOME[n][0]) for n in SHARES}
    held = pd.DataFrame(held).mean(axis=1).dropna() / 100
    show("beside it: the three indices held, no cost", held)


if __name__ == "__main__":
    main()
