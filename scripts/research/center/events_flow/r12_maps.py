# ruff: noqa: E501, E741
"""events_flow-r12: three ties of coins as one matrix each, known before a day, and how far they are the same.

owners   shared owners of the last three windows that ended by `last`, less what size and age alone would give
theme    cosine of tags (r12_theme), a list of 1 January 2027
price    likeness of daily moves over the 180 days that end with `last`

    r12_maps.py <scratch>   compares the three on every window; no return, no price change leaves"""
import sys
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "cross_asset")]
import r10_map as m  # noqa: E402
import r12_door as door  # noqa: E402
import r12_theme as theme  # noqa: E402

KINDS = ("owners", "theme", "price")
SCRATCH: Path | None = None


@cache
def windows() -> list[dict]:
    """Every window of the mended map: counts shared O, counts by chance E, size and age of the coins."""
    out = []
    for w in m.load(SCRATCH, "month"):
        w = m.admit(w)
        p = w["s"][w["s"].side < 2]
        O, E, _ = m.links(p, w["coins"])
        f = w["f"].loc[w["coins"]].copy()
        f["people"] = np.log(p.drop_duplicates(["who", "coin"]).groupby("coin").size().reindex(w["coins"]).to_numpy() + 1)
        c = w["coins"]
        out.append({"end": w["d"][-1], "O": pd.DataFrame(O, c, c), "E": pd.DataFrame(E, c, c), "f": f})
    return sorted(out, key=lambda w: w["end"])


def known(last: pd.Timestamp) -> list[dict]:
    return [w for w in windows() if w["end"] <= last][-3:]


@cache
def owners(end: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Links left after size and age (log), and raw log links, from the three windows known at `end`."""
    ws = known(end)
    c = list(ws[-1]["f"].index)
    O, E = (sum(w[k].reindex(index=c, columns=c).fillna(0).to_numpy() for w in ws) for k in ("O", "E"))
    R, _ = m.left(O, E, ws[-1]["f"])
    return pd.DataFrame(R, c, c), pd.DataFrame(np.log((O + 1) / (E + 1)), c, c)


def maps(last: pd.Timestamp) -> dict[str, pd.DataFrame]:
    """The three ties, each on its own coins, from what was known at the end of the day `last`."""
    like = door.likeness(last)
    out = {"price": like, "theme": theme.likeness(list(like.index))}
    if known(last):
        out["owners"] = owners(known(last)[-1]["end"])[0]
    return out


def same(a: pd.DataFrame, b: pd.DataFrame) -> float:
    i, j = np.triu_indices(len(a), 1)
    return m.rho(a.to_numpy()[i, j], b.to_numpy()[i, j])


def explained(y: pd.DataFrame, xs: list[pd.DataFrame]) -> float:
    i, j = np.triu_indices(len(y), 1)
    r = lambda d: pd.Series(d.to_numpy()[i, j]).rank().to_numpy()  # noqa: E731
    A = np.column_stack([np.ones(len(i)), *[r(x) for x in xs]])
    v = r(y)
    e = v - A @ np.linalg.lstsq(A, v, rcond=None)[0]
    return 1 - e.var() / v.var()


def compare() -> pd.DataFrame:
    rows, before = [], None
    for w in windows():
        if w["end"] < pd.Timestamp("2021-01-25"):
            continue
        q = maps(w["end"])
        c = [x for x in q["owners"].index if x in q["price"].index]
        a = {k: v.loc[c, c] for k, v in q.items()}
        rng = np.random.default_rng(7)
        p = rng.permutation(len(c))
        near = {k: [set(np.argsort(-v.to_numpy()[i])[:5]) for i in range(len(c))] for k, v in a.items()}
        both = lambda x, y: float(np.mean([len(s & t) / 5 for s, t in zip(near[x], near[y], strict=True)]))  # noqa: B023, E731
        row = {"end": w["end"].date(), "coins": len(c), "all coins": len(q["price"]), "owners-theme": same(a["owners"], a["theme"]), "owners-price": same(a["owners"], a["price"]), "theme-price": same(a["theme"], a["price"]),
               "by lot": same(a["owners"], a["price"].iloc[p, p]), "owners from both": explained(a["owners"], [a["theme"], a["price"]]), "price from both": explained(a["price"], [a["theme"], a["owners"]]),
               "five nearest: o-t": both("owners", "theme"), "o-p": both("owners", "price"), "t-p": both("theme", "price"), "by lot, of 5": 5 / (len(c) - 1)}
        if before is not None:
            d = [x for x in c if x in before.index]
            row["price, next window"] = same(before.loc[d, d], a["price"].loc[d, d])
        before = a["price"]
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    SCRATCH = Path(sys.argv[1])
    t = compare()
    print(t.round(2).to_string(index=False))
    print("\nmean:\n" + t.drop(columns="end").mean().round(2).to_string())
    y = pd.to_datetime(t.end).dt.year
    print("\nby year:\n" + t.drop(columns="end").groupby(y).mean().round(2).T.to_string())
