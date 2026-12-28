# ruff: noqa: E501
"""How much of the best-three half-year book hangs on single names: the rule run as if a name had never been in the index."""

from __future__ import annotations

import pandas as pd
import run as q

T = pd.Timestamp


def main() -> None:
    mk = q.Market(q.load("2026-12-11"))
    full = mk.member.copy()
    for a in ("2001-01-01", "2015-01-01"):
        e = "2014-12-31" if a < "2015" else "2026-12-11"
        gain: dict[str, float] = {}
        for p in range(6):
            for _, names, _, _, _ in q.book(mk, 6, 6, 3, T(a), T(e), p)[1]:
                for n in names:
                    gain[n] = gain.get(n, 0) + 1
        often = sorted(gain, key=gain.get, reverse=True)[:8]
        print(a[:4], "held most often", {n: int(gain[n]) for n in often})
        for out in ([], ["NVDA"], ["SNDK"], ["PLTR"], ["TSLA"], ["NVDA", "SNDK"], ["NVDA", "SNDK", "PLTR", "TSLA"], often[:3]):
            mk.member = full.copy()
            mk.member[:, [mk.names.index(n) for n in out if n in mk.names]] = False
            f = q.figures(q.mean_book(mk, 6, 6, 3, T(a), T(e))[0], mk)
            print("  without", out or "none", f"{f['a year']:.1%} a year, SPY {f['SPY']:.1%}, Sharpe {f['sharpe']:.2f} ({f['SPY sharpe']:.2f}), largest loss {f['max loss']:.0%}, t of the lead {f['t lead']:.2f}")
        mk.member = full.copy()


if __name__ == "__main__":
    main()
