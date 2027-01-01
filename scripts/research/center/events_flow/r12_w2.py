# ruff: noqa: E501
"""events_flow-r12, workshop, links 4 to 6 on the owners' tie: falls or rises, where it is stronger, what else explains it. Learning quarters only.

    r12_w2.py <scratch> signs | where | else"""
import sys
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import r12_door as door  # noqa: E402
import r12_lab as lab  # noqa: E402
import r12_maps as maps  # noqa: E402

DAY, HOUR = lab.DAY, lab.HOUR


def falls(u, names, t):
    return np.minimum(u, 0)


def rises(u, names, t):
    return np.maximum(u, 0)


def before(t):
    return (t - HOUR).normalize() - DAY


def trade(t, names):
    return door.usual().loc[before(t)].reindex(names).to_numpy()


def large(u, names, t):
    v = trade(t, names)
    return np.where(v >= np.nanmedian(v), u, 0)


def small(u, names, t):
    v = trade(t, names)
    return np.where(v < np.nanmedian(v), u, 0)


@cache
def close():
    x = door.hours()
    full = pd.date_range(x.index.min(), x.index.max(), freq="h")
    return np.log(x.reindex(full))


@cache
def funding():
    """Mean rate of the last three days, known at the end of the hour."""
    f = door.hours("funding")
    full = pd.date_range(f.index.min(), f.index.max(), freq="h")
    return f.reindex(full).rolling(72, min_periods=8).mean()


@cache
def market(t):
    """Mean move of the listed coins over the seven days to t; empty if it would need a closed quarter."""
    p = close()
    if t - 7 * DAY not in p.index:
        return np.nan
    ok = door.listed().loc[before(t)]
    n = [c for c in ok.index[ok] if c in p]
    return float((p.loc[t, n] - p.loc[t - 7 * DAY, n]).mean())


def own_past(t, names):
    """The coin's own moves over 3, 7 and 28 days, each as a score; where a closed quarter begins, nothing."""
    p = close()
    out = []
    for d in (3, 7, 28):
        s = t - d * DAY
        v = (p.loc[t, names] - p.loc[s, names]).to_numpy() if s in p.index else np.full(len(names), np.nan)
        out.append(np.nan_to_num(lab.score(v[:, None])[:, 0]))
    return np.column_stack(out)


def traits(t, names):
    """Size of trade, width of moves, funding of three days, as scores."""
    v = [trade(t, names), door.swing().loc[before(t)].reindex(names).to_numpy(), funding().loc[t, names].to_numpy()]
    return np.column_stack([np.nan_to_num(lab.score(x[:, None])[:, 0]) for x in v])


if __name__ == "__main__":
    maps.SCRATCH = Path(sys.argv[1])
    x, own = door.hours(), ["owners"]
    if sys.argv[2] == "signs":
        for band in ("hours", "days"):
            lab.run(x, band, [("owners", falls), ("owners", rises)], joint=True).show(f"LINK 4, {band}: the ties' falls and rises at once")
    if sys.argv[2] == "where":
        half = lambda up: lambda t, n: (trade(t, n) >= np.nanmedian(trade(t, n))) == up  # noqa: E731
        lab.run(x, "days", own, keep=half(True)).show("LINK 5a, large coins judged")
        lab.run(x, "days", own, keep=half(False)).show("LINK 5a, small coins judged")
        lab.run(x, "days", [("owners", large), ("owners", small)], joint=True).show("LINK 5a, moves of large and of small ties at once")
        lab.run(x, "days", own, when=lambda t: market(t) < 0).show("LINK 5b, market fell over seven days")
        lab.run(x, "days", own, when=lambda t: market(t) >= 0).show("LINK 5b, market rose over seven days")
        dear = lambda up: lambda t, n: (np.nan_to_num(funding().loc[t, n].to_numpy()) >= np.nanmedian(funding().loc[t, n])) == up  # noqa: E731
        lab.run(x, "days", own, keep=dear(True)).show("LINK 5c, coins with high funding (borrowed money on the buyers' side)")
        lab.run(x, "days", own, keep=dear(False)).show("LINK 5c, coins with low funding")
    if sys.argv[2] == "else":
        lab.run(x, "days", own, also=own_past).show("LINK 6a, own 3, 7 and 28 days held equal")
        lab.run(x, "days", own, also=traits).show("LINK 6b, size, width and funding held equal")
