# ruff: noqa: E501
"""After the read, description only: holes in the data, the carry pair marked only when both sides traded, doubts about each book.

``python after_read.py dev|full``. The frozen rule is not changed.
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

WHICH = sys.argv[1]
sys.argv = ["after_read", "--dev"]
import engine_screen as eng  # noqa: E402
import read as r  # noqa: E402

END, A, E = ("2024-12-31", "2021-04-01", "2024-12-29") if WHICH == "dev" else ("2026-12-24", "2025-01-01", "2026-12-21")
SPOT = r.STORE / "nl_results/coin_premia" / WHICH


def clean_carry(mult: float = 1.0, lag: int = 1) -> pd.DataFrame:
    """Same rule; a day on which one side did not trade is no price for either side."""
    keep = eng.run

    def run(P: dict, **k) -> pd.DataFrame:
        dead = (P["bn_quote"].fillna(0) <= 0) | (P["spot_quote"].fillna(0) <= 0)
        Q = P | {f"{x}_close": P[f"{x}_close"].mask(dead) for x in ("bn", "spot")}
        return keep(Q, **k)

    r.eng.run = run
    try:
        return r.carry(END, SPOT, mult, lag)
    finally:
        r.eng.run = keep


def main() -> None:
    P = {k: pd.read_parquet(r.PANEL / f"{k}.parquet").loc[A:END] for k in ("close", "quote")}
    stale = (P["close"].notna() & (P["quote"] == 0)).sum(axis=1)
    print("days on which 3 or more perpetuals have a price without trading:", {str(k.date()): int(v) for k, v in stale[stale > 2].items()})
    c, b, c2, late = r.carry(END, SPOT).loc[A:E], clean_carry().loc[A:E], clean_carry(2).loc[A:E], clean_carry(lag=2).loc[A:E]
    for k, x in (("carry as frozen", c), ("carry, both sides traded", b), ("the same, double costs", c2), ("the same, a day later", late)):
        n = x.net
        print(f"{k}: Sharpe {r.sr(n):.2f} t {r.nwt(n, 30):.2f} a year {n.mean() * 365:.3f} vol {n.std() * 365**0.5:.3f} largest loss {(n.cumsum() - n.cumsum().cummax()).min():.3f} "
              f"in pairs {x.used.mean():.2f}", {str(y): round(g.sum(), 4) for y, g in n.groupby(n.index.year)}, "funding before all costs", round(x.funding.mean() * 365, 3))
    out = r.regions(END, "daily" if WHICH == "dev" else "daily_full")
    for k in ("regions", "America", "Korea", "us_share"):
        n = out[k].loc[A:E].net
        s = n.sort_values()
        print(k, "Sharpe", round(r.sr(n), 2), "without best 10 days", round(r.sr(n.drop(s.index[-10:])), 2), "without worst 10", round(r.sr(n.drop(s.index[:10])), 2),
              "price", round(out[k].loc[A:E].price.mean() * 365, 3), "funding", round(out[k].loc[A:E].funding.mean() * 365, 3), "months positive", round(float((n.resample("ME").sum() > 0).mean()), 2),
              "coins", int(np.nan_to_num(out[k].loc[A:E].names.mean())))


if __name__ == "__main__":
    main()
