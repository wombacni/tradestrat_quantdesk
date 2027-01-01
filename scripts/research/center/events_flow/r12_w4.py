# ruff: noqa: E501
"""events_flow-r12, workshop: the circle rose and this coin has not yet. Learning quarters only.

    r12_w4.py <scratch>"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import r12_book as b  # noqa: E402
import r12_door as door  # noqa: E402
import r12_lab as lab  # noqa: E402
import r12_maps as maps  # noqa: E402
from r12_w2 import rises  # noqa: E402


def z(v):
    return lab.score(np.asarray(v, float)[:, None])[:, 0]


def gap(kind="owners", turn=None, lot=None, weight=1.0):
    """Place of the ties' move less place of the coin's own move."""
    side = b.tie(kind, turn, lot)
    return lambda W, u, names, t, r: z(side(W, u, names, t, r)) - weight * z(u)


def back(W, u, names, t, r):
    """The coin's own move turned round; only coins with an owners' tie, as in `gap`."""
    has = np.nan_to_num(b.tie("owners")(W, u, names, t, r), nan=np.inf)
    return np.where(np.isinf(has), np.nan, -u)


if __name__ == "__main__":
    maps.SCRATCH = Path(sys.argv[1])
    x = door.hours()
    rows = []
    for name, make, w in (("circle less own, 1 day", gap(), 24), ("own turned round, 1 day", back, 24), ("circle's rises less own, 1 day", gap(turn=rises), 24), ("circle less own, 3 days", gap(), 72)):
        s = b.scores(x, make, window=w)
        rows += [b.book(x, s, h).show(f"{name}, held {h}") for h in (3, 7)]
    b.table(rows)
    print()
    tw = []
    for k in range(1, 9):
        s = b.scores(x, gap(lot=k))
        tw += [b.book(x, s, h).show(f"twin {k} less own, held {h}") for h in (3, 7)]
    b.table(tw)
