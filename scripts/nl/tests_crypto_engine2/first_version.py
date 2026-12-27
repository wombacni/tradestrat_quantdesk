"""The first engine's 800 audited chart patterns, read by the second version.

    python scripts/nl/tests_crypto_engine2/first_version.py

Two questions for every detection the audit judged by eye:
(a) *own lines*: the second version's checklist on the very points and lines the first engine drew;
(b) *own eyes*: does the second version itself see a pattern of that name, or of another name on the
    same side, that breaks within three bars of the signal?
The audit's eye is the reference. The checklist's tolerances were set with these 800 in view, so
the table shows how the rules differ, not how good they are: for that there is the fresh sample.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests_crypto_engine2 import coins as ck  # noqa: E402
from tests_crypto_engine2 import detect2 as d2  # noqa: E402
from tests_crypto_engine2.audit import judge  # noqa: E402
from tests_crypto_engine2.audit.data import BANDS, CHART, TWIN  # noqa: E402
from tests_crypto_engine2.audit.data import FOLDER as AUDIT  # noqa: E402

NEW = {"triangle": "ascending_triangle"}                      # its name in the second version
NEAR = 3


def audited() -> pd.DataFrame:
    """The audit's sample of chart patterns with the eye's verdict; the tight base left out, which
    the second version does not call."""
    f = pd.read_parquet(AUDIT / "sample.parquet")
    f = f[f["rule"].isin(CHART) & (f["rule"] != "base")]
    f = f.merge(judge.by_eye(), on=["rule", "place"], how="left").assign(
        name=lambda x: x["rule"].map(lambda n: NEW.get(n, n)))
    return f.reset_index(drop=True)


def shape(s: d2.Series, row, a: int) -> tuple[d2.Shape | None, bool]:
    """(the first engine's drawing judged by the second version's checklist, read upside down?).
    ``a``: row of the first bar of the series."""
    turned = row.rule in TWIN
    c = d2.View(s.turned() if turned else s, int(row.t) - a, early=False)
    t = c.t

    def near(x, k, lo, hi):                                    # the engine marks a smoothed line
        b, e = max(lo, k - 2), min(hi, k + 2)
        return b + int(np.argmin(x[b: e + 1])) if e >= b else k
    low = lambda k, lo=0, hi=t - 1: near(c.l, k, lo, hi)  # noqa: E731
    high = lambda k, lo=0, hi=t - 1: near(-c.h, k, lo, hi)  # noqa: E731
    same = TWIN.get(row.rule, row.rule)
    with np.errstate(all="ignore"):
        if row.rule in BANDS:
            b, up, lo = t - int(row.n), (row.u0, row.us), (row.l0, row.ls)
            if turned:
                up, lo = (-lo[0], -lo[1]), (-up[0], -up[1])
            if b < 0:
                return None, turned
            got = d2.between_lines(c, b, up[0] - up[1] * b, up[1], lo[0] - lo[1] * b, lo[1],
                                   name=same)
            return got, turned
        k = [int(v) - a for v in json.loads(row.anchors).values()]
        if min(k) < 0:
            return None, turned
        if same == "double_bottom":
            x, y = low(k[0]), low(k[2])
            got = d2.double(c, x, x + 1 + int(np.argmax(c.h[x + 1: y])), y)
        elif same == "triple_bottom":
            x, y, z = (low(v) for v in k[:3])
            p, q = (i + 1 + int(np.argmax(c.h[i + 1: j])) for i, j in ((x, y), (y, z)))
            got = d2.triple(c, x, p, y, q, z)
        elif same == "inverse_head_shoulders":
            got = d2.shoulders(c, low(k[0]), high(k[1]), low(k[2]), high(k[3]), low(k[4]))
        elif same == "triangle":
            x, u, y, v = k[:4]
            top = max(float(c.h[x]), float(c.h[y]))
            g = float(c.l[v] - c.l[u]) / max(v - u, 1)
            got = d2.between_lines(c, min(x, u), top, 0.0, float(c.l[u]) - g * u, g,
                                   name="ascending_triangle")
        elif same in ("flag", "pennant"):
            got = d2.flag(c, k[0], k[1], same == "pennant")
        elif row.rule == "cup":
            got = d2.cup(c, k[0], k[2])
        else:
            got = d2.rounding(c, k[0])
    return got.settled() if got is not None else None, turned


def as_call(s: d2.Series, row, a: int) -> d2.Call | None:
    """In the form of the second version's calls, for the pictures and the marking viewer."""
    got, turned = shape(s, row, a)
    if got is None:
        return None
    c = d2.View(s, int(row.t) - a)
    call = d2._call(c, got, [], turned, True)
    call.name = NEW.get(row.rule, row.rule)
    return call


def seen(s: d2.Series, name: str, t: int) -> tuple[str, str]:
    """What the second version sees within three bars: (same name, any name on that side)."""
    turned = name in d2.TURNED.values() and name not in d2.TURNED
    best = {"same": "nothing", "any": "nothing"}
    rank = ("clean", "borderline", "nothing")
    # shapes that may break either way were called by the first engine on the upward break only
    side = s.turned() if turned else s
    for q in range(max(d2.K["warm"], t - NEAR), min(t + NEAR + 1, len(s))):
        if not side.close[q] > side.high[q - d2.K["break"]["leaves"]: q].max():
            continue
        for x in d2.at_bar(d2.View(side, q), turned, True, ("clean", "borderline")):
            own = d2.TURNED.get(x.name, x.name) if turned else x.name
            for key in ("same", "any") if own == name else ("any",):
                best[key] = min(best[key], x.verdict, key=rank.index)
    return best["same"], best["any"]


def table() -> pd.DataFrame:
    out = []
    for r in audited().itertuples():
        a, s = ck.piece_at(r.size, r.i, r.t) or (0, None)
        row = {"rule": r.name, "eye": r.eye, "half": r.half, "size": r.size}
        if s is None or r.t - a < d2.K["warm"]:
            out.append(row | {"own_lines": "too young", "same": "too young", "any": "too young"})
            continue
        got, _ = shape(s, r, a)
        miss = [] if got is None else [x.key for x in got.items if x.failed]
        same, any_ = seen(s, r.name, r.t - a)
        out.append(row | {"own_lines": "dropped" if got is None else got.verdict,
                          "quality": np.nan if got is None else got.quality,
                          "missed": "; ".join(miss), "same": same, "any": any_})
    return pd.DataFrame(out)


if __name__ == "__main__":
    f = table()
    ck.FOLDER.mkdir(parents=True, exist_ok=True)
    f.to_csv(ck.FOLDER / "first_version.csv", index=False)
    for key in ("own_lines", "same", "any"):
        print(key)
        print(pd.crosstab(f["eye"], f[key], margins=True).to_string())
    t = f.assign(ok=f["same"] == "clean", some=f["any"] == "clean", own=f["own_lines"] == "clean")
    print(t.pivot_table(index="rule", columns="eye", values=["ok", "some", "own"], aggfunc="sum")
          .to_string())
