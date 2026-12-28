# ruff: noqa: E501
"""Turnover and second moments for the idea cards of crypto-r01. No mean return, Sharpe ratio or sum of a changed rule is computed or printed.

Days to 29 December 2024. Every daily series of a book is demeaned at once; what is printed is turnover, exposure, deviations and correlations,
plus two descriptions of the market: mean funding of the coins, and whether a coin's volatility rises after gains or after losses.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/neutral")]
import os  # noqa: E402

from crypto_books import raw_weights, scaled  # noqa: E402
from crypto_signals import CFG, load, returns, signals  # noqa: E402

STORE = Path(os.environ["QUANTDESK_STORE"])
A, Z, END = "2021-03-01", "2024-12-29", "2024-12-30"
YEARS = 3.83


def hold(w: pd.DataFrame, sg: pd.DataFrame, R: pd.DataFrame) -> pd.DataFrame:
    """Money position fixed when the coin's trend score changes its sign (or the coin comes or goes), then left to drift with the price."""
    x, s, r = w.to_numpy(), np.sign(sg.fillna(0).to_numpy()), R.fillna(0).to_numpy()
    h, cur, old = np.zeros_like(x), np.zeros(x.shape[1]), np.zeros(x.shape[1])
    for t in range(len(x)):
        new = (s[t] != old) | (x[t] == 0) | (cur == 0)
        cur = np.where(new, x[t], cur)
        h[t], old = cur, s[t]
        cur = cur * (1 + r[t])
    return pd.DataFrame(h, w.index, w.columns)


def main() -> None:
    P = load(STORE / "nl_results/coin_neutral/panel/h00", END)
    _, ok, vol, _, _ = signals(P)
    R = returns(P)
    c = P["close"]
    sg = sum(np.sign(c / c.shift(k) - 1).fillna(0) for k in CFG["trend"]["days"]) / len(CFG["trend"]["days"])
    w = raw_weights(P)[0]["trend"]
    B = {"trend as on record (00:00 part)": scaled(w, P, R), "size fixed at entry, winners run": scaled(hold(w, sg.where(ok), R), P, R)}
    D = {}
    for k, h in B.items():
        g = (h * R.fillna(0)).sum(axis=1).loc[A:Z]
        D[k] = g - g.mean()
        x = h.loc[A:Z]
        ch = h.diff().abs().loc[A:Z]
        print(f"{k}: turnover {ch.sum(axis=1).mean() * 365:.0f} times the money a year (long side {ch.where(x > 0, 0).sum(axis=1).mean() * 365:.0f}), long {x.clip(lower=0).sum(axis=1).mean():.2f}, short {-x.clip(upper=0).sum(axis=1).mean():.2f}, "
              f"deviation {D[k].std() * 365**.5:.1%}, largest single position, median day {x.abs().max(axis=1).median():.1%}, 99th percentile {x.abs().max(axis=1).quantile(.99):.0%}")
    a, b = D.values()
    b = b * a.std() / b.std()
    te = (b - a).std() * 365**0.5
    print(f"size fixed at entry against record, equal deviation: correlation {a.corr(b):.2f}, deviation of the difference {te:.1%} a year, smallest lead visible in {YEARS} years (one-sided 5%, 80% power) {2.49 * te / YEARS**.5:.1%} a year")

    lr = np.log(c).diff().where(ok)
    v1, r1 = np.log(vol.shift(-30) / vol), lr.rolling(30, min_periods=25).sum() / (vol * 30**0.5)
    rows = {}
    for y in ("2021", "2022", "2023", "2024"):
        u, d = v1.where(r1 > 1).loc[y].stack().dropna(), v1.where(r1 < -1).loc[y].stack().dropna()
        rows[y] = {"after a strong rise": f"{u.median():+.0%}", "n": len(u), "after a strong fall": f"{d.median():+.0%}", "n fall": len(d), "all": f"{v1.where(ok).loc[y].stack().median():+.0%}"}
    print("log change of a coin's 30-day deviation over the next 30 days, median coin-day (last value uses prices to the end of 2024)\n", pd.DataFrame(rows).T.to_string())

    f = P["funding_day"].where(ok).loc[A:Z] * 365
    up = sg.where(ok).loc[A:Z] > 0
    print("funding a year, mean over coins and days, by year: all", f.mean(axis=1).groupby(f.index.year).mean().round(3).to_dict(), "| coins in an upward trend", f.where(up).mean(axis=1).groupby(f.index.year).mean().round(3).to_dict())


if __name__ == "__main__":
    main()
