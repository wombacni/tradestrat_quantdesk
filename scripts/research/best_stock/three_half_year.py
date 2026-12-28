# ruff: noqa: E501
"""Best three of the past half year held for half a year, plain and only while the market trends up. ``python three_half_year.py``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import run as q

C = q.CFG["three_half_year"]
T = pd.Timestamp


def gate(mk: q.Market, days: int) -> pd.Series:
    """1 on days whose return is earned in the book: decided at a month end, in force from the close after it."""
    b = pd.Series(mk.bench, mk.days)
    up = (b > b.rolling(days).mean()).where(b.rolling(days).mean().notna())
    s = pd.Series(np.nan, mk.days)
    s.iloc[mk.ends] = up.iloc[mk.ends].astype(float).to_numpy()
    return s.ffill().shift(2)                                                    # close of t, filled at t+1, earns from t+2


def overlay(r: pd.Series, g: pd.Series, cash: pd.Series, cost: float = 5e-4) -> pd.Series:
    g = g.reindex(r.index).fillna(1)
    return g * r + (1 - g) * cash.reindex(r.index) - cost * g.diff().abs().fillna(0)


def line(name: str, r: pd.Series, cash: pd.Series) -> dict:
    eq = (1 + r).cumprod()
    y = (1 + r).groupby(r.index.year).prod() - 1
    return {"book": name, "10,000 became": round(1e4 * eq.iloc[-1]), "a year %": round((eq.iloc[-1] ** (252 / len(r)) - 1) * 100, 1), "vol %": round(r.std() * 252**0.5 * 100, 1),
            "sharpe": round((r - cash.reindex(r.index)).mean() / r.std() * 252**0.5, 2), "largest loss %": round(((eq / eq.cummax()).min() - 1) * 100), "worst year %": round(y.min() * 100), "years up": f"{(y > 0).sum()}/{len(y)}"}


def main() -> None:
    mk = q.Market(q.load("2026-12-11"))
    end = mk.days[-1]
    cash = pd.Series(mk.cash, mk.days).ffill() / 252
    spy = pd.Series(mk.bench, mk.days).pct_change()
    w, h, n = C["watch_months"], C["hold_months"], C["names"]
    pd.set_option("display.width", 220)
    keep = {}
    for a, e in (("2001-01-01", "2014-12-31"), ("2015-01-01", str(end.date())), ("2001-01-01", str(end.date()))):
        r, _ = q.mean_book(mk, w, h, n, T(a), T(e))
        g = gate(mk, C["filter_days"])
        rows = [line("best three, plain", r, cash), line("best three, filter 200", overlay(r, g, cash), cash)]
        rows += [line(f"best three, filter {d}", overlay(r, gate(mk, d), cash), cash) for d in C["neighbours"]]
        s = spy.reindex(r.index)
        rows += [line("SPY", s, cash), line("SPY, filter 200", overlay(s, g, cash), cash)]
        share = float(g.reindex(r.index).fillna(1).mean())
        rows.append(line(f"best three at {share:.0%} all the time, rest bills", share * r + (1 - share) * cash.reindex(r.index), cash))
        print(f"\n{r.index[0].date()} to {r.index[-1].date()}, invested {share:.0%} of days, switches {int(g.reindex(r.index).diff().abs().sum())}\n", pd.DataFrame(rows).to_string(index=False))
        by = {}
        for p in range(h):
            x, _ = q.book(mk, w, h, n, T(a), T(e), p)
            d = x.pct_change().dropna()
            by[f"{x.index[0]:%b}/{x.index[0] + pd.DateOffset(months=6):%b}"] = (round(1e4 * x.iloc[-1] / x.iloc[0]), round(1e4 * float((1 + overlay(d, g, cash)).prod())))
        print("each starting month on its own (plain, filter):", by)
        f = overlay(r, g, cash)
        for k, u, v in (("filter over plain", f, r), ("plain over SPY", r, s), ("filter over SPY", f, s)):
            m = (np.log1p(u) - np.log1p(v)).resample("ME").sum()
            print("  monthly log lead,", k, round(m.mean() * 1200, 1), "points a year, t", round(q.nwt(m.to_numpy()), 2))
        keep[a, e] = (r, f, s)
    r, f, s = keep["2001-01-01", str(end.date())]
    y = pd.DataFrame({"plain": r, "filter": f, "SPY": s})
    print("\nyears %\n", ((1 + y).groupby(y.index.year).prod() - 1).mul(100).round(0).astype(int).T.to_string())
    x, log = q.book(mk, w, h, n, T("2015-01-01"), end, 0)
    print("\nJanuary and July start, trades since 2015")
    for d, names, was, got, sp in log:
        print(f"  {d.date()} {', '.join(names):28s} past {was:5.0%} then {got:5.0%} SPY {sp:4.0%}")
    y.to_parquet(q.STORE / "nl_results/best_stock/three_half_year.parquet")


if __name__ == "__main__":
    main()
