# ruff: noqa: E501
"""Round cross_asset-r12, look 2: S&P years, learning half, preferred shares (small bonds were not taken by that index: no
burst of trade). Same index day, same sessions: papers listed 5 to 15 sessions before the list was fixed (bought by the
funds on the third Friday) less papers listed 1 to 10 sessions after it (which wait a quarter).

For each waiting paper, from the close of its session 1 to the close of the index day: mean own return of the bought papers
over the same sessions less the waiting paper's. Mean over the waiting papers of an index day, each index day alike.

    python r12_look2.py count|run <scratch>
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location("ca_r12_look", Path(__file__).with_name("r12_look.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)


def index_days(s: pd.DatetimeIndex) -> dict[int, int]:
    """Session of the third Friday of January, April, July, October (2015 to January 2019) -> session on which the list was
    fixed, five sessions before the month's first Friday."""
    out = {}
    for x in s[(s >= "2015-01-01") & (s <= "2019-01-31")]:
        if x.weekday() == 4 and 15 <= x.day <= 21 and x.month in (1, 4, 7, 10):
            ff = pd.Timestamp(x.year, x.month, 1)
            ff += pd.Timedelta(days=(4 - ff.weekday()) % 7)
            out[s.get_loc(x)] = s.searchsorted(ff) - 5
    return out


def pairs(w: L.World) -> list[tuple[int, list[str], list[str]]]:
    n = w.t[w.t.new & (w.t.kind == "pfd")]
    p = w.p0[n.index]
    rows = []
    for i, r in index_days(w.s).items():
        alive = pd.Series(w.live[i, [w.col[k] for k in n.index]], index=n.index)
        before = n.index[(p >= r - 15) & (p <= r - 5) & alive]
        after = n.index[(p >= r + 1) & (p <= r + 10) & alive]
        if len(before) and len(after):
            rows.append((i, list(before), list(after)))
    return rows


def main() -> None:
    what, out = sys.argv[1], Path(sys.argv[2])
    w = L.World(out)
    q = pairs(w)
    if what == "count":
        print("index days with both sides:", len(q), "| bought papers", sum(len(b) for _, b, _ in q), "| waiting papers", sum(len(a) for _, _, a in q))
        print("by index day, bought and waiting:", ", ".join(f"{w.s[i]:%Y-%m} {len(b)}/{len(a)}" for i, b, a in q))
        h = [i - int(w.p0[k]) - 1 for i, _, a in q for k in a]
        print("sessions compared, fewest, middle, most:", *np.quantile(h, [0, .5, 1]).astype(int))
        miss = sum(k not in w.paid for _, b, a in q for k in b + a)
        print("papers without any payment on file or mended:", miss)
        return
    if what != "run" or (out / "look2.parquet").exists():
        raise SystemExit("count or run; the look is taken once")
    rows = []
    for i, b, a in q:
        for k in a:
            x = int(w.p0[k]) + 1
            bought, waits = w.ret(np.array([w.col[j] for j in b]), x, i).mean(), w.ret(w.col[k], x, i)
            y = w.ret(w.yard(x, "pfd"), x, i).mean()
            rows.append({"day": w.s[i], "ticker": k, "diff": bought - waits, "bought": bought - y, "waits": waits - y})
    m = pd.DataFrame(rows)
    m.to_parquet(out / "look2.parquet")
    a, e, k = L.by_day(m, "diff")
    c, f = L.by_paper(m, "diff")
    print("LOOK 2. S&P years, learning half, bought less waiting papers over the same sessions to the index day, before cost")
    print(f"HEADLINE: each index day alike {100 * a:+.2f}% (error {100 * e:.2f}, {k} days); each waiting paper alike {100 * c:+.2f}% (error {100 * f:.2f}, {len(m)})")
    g = m.groupby("day")["diff"].mean()
    print(f"index days above zero {(g > 0).sum()} of {len(g)} (single days are not shown: some rest on one or two papers)")
    print("beside it: bought papers over older ones {:+.2f}%, waiting papers over older ones {:+.2f}%".format(*(100 * m.groupby("day")[v].mean().mean() for v in ("bought", "waits"))))


if __name__ == "__main__":
    main()
