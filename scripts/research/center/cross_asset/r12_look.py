# ruff: noqa: E501
"""Round cross_asset-r12, the workshop: measuring a case. Used by every look; holds no look itself.

A case is a paper bought at the close of session a and valued at the close of session b (session 0 = first price). Its lead is
its own return (price and payments) less the mean return of the yardstick over the same sessions.
Yardstick: older papers behind the door of the same kind (preferred shares of closed-end funds count as preferred), listed
more than 250 sessions, 20 to 30 dollars, traded on the day, and a payment in the 130 calendar days before, all at the
close of the start; the same papers to the end, one that ends on the way is carried at its last price. At least 20 papers.
"""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location("ca_r12_halves", Path(__file__).with_name("r12_halves.py"))
door = importlib.util.module_from_spec(spec)
spec.loader.exec_module(door)


class World:
    """The open papers as tables of sessions by papers."""

    def __init__(self, out: Path, prices: pd.DataFrame | None = None, no_payments: bool = False):
        t, d = door.learning(out)
        self.t = t.set_index("ticker")
        self.t["group"] = self.t.kind.replace("cefpfd", "pfd")
        self.close = d.pivot(index="date", columns="ticker", values="close").reindex(columns=self.t.index)
        if prices is not None:
            self.close = prices.reindex_like(self.close).where(self.close.notna())
        self.raw = d.pivot(index="date", columns="ticker", values="closeunadj").reindex(columns=self.t.index)
        self.volume = d.pivot(index="date", columns="ticker", values="volume").reindex(columns=self.t.index)
        self.s = self.close.index
        pos = pd.Series(range(len(self.s)), index=self.s)
        self.p0 = self.t["first"].map(pos)
        self.age0 = self.p0.where(self.t.new, -10_000)      # papers of before 2015 are old at any time
        pay = pd.read_parquet(out / "payments_mended.parquet")
        pay = pay[pay.ticker.isin(self.t.index) & (pay.date <= self.s[-1])].copy()
        pay["p"] = self.s.searchsorted(pay.date)
        pay = pay[pay.p < len(self.s)]
        # the first payment of a new paper, where it is a mended one, is odd: what accrues since 20 days before the first price
        for n, g in pay[pay.ticker.isin(self.t.index[self.t.new])].sort_values("date").groupby("ticker"):
            if g.how.iloc[0] == "mended":
                pay.loc[g.index[0], "value"] *= ((g.date.iloc[0] - self.t["first"][n]).days + 20) / 91.3
        P = np.zeros(self.close.shape)
        raw, adj = self.raw.to_numpy(), self.close.to_numpy()
        col = {n: i for i, n in enumerate(self.t.index)}
        self.paid = {n: g.p.to_numpy() for n, g in pay.groupby("ticker")}
        scale = np.ones_like(adj) if prices is not None else adj / raw     # splits: the payment in units of the adjusted price
        if not no_payments:
            for n, p, v in zip(pay.ticker, pay.p, pay.value, strict=True):
                k = scale[p, col[n]]
                P[p, col[n]] += v * (k if np.isfinite(k) else 0.0)
        self.cash = np.cumsum(P, axis=0)
        self.px = self.close.ffill().to_numpy()
        self.live = self.close.notna().to_numpy()
        self.col = col
        self.groups = self.t.group.to_numpy()
        self.recent = np.zeros(self.close.shape, bool)
        days = self.s.to_numpy()
        for n, p in self.paid.items():
            last = np.full(len(days), np.datetime64("1900-01-01"), dtype="datetime64[ns]")
            last[p] = days[p]
            last = np.maximum.accumulate(last)
            self.recent[:, col[n]] = (days - last) <= np.timedelta64(130, "D")

    def ret(self, j: np.ndarray | int, a: int, b: int) -> np.ndarray:
        return (self.px[b, j] + self.cash[b, j] - self.cash[a, j]) / self.px[a, j] - 1

    def yard(self, a: int, group: str, without: set[str] | None = None) -> np.ndarray:
        raw = self.raw.to_numpy()[a]
        ok = self.live[a] & self.recent[a] & (raw >= 20) & (raw <= 30) & (self.volume.to_numpy()[a] > 0) & (self.groups == group) & (a - self.age0.to_numpy() > 250)
        if without:
            ok &= ~self.t.index.isin(without)
        return np.flatnonzero(ok)

    def case(self, n: str, a: int, b: int, without: set[str] | None = None) -> dict:
        j = self.col[n]
        y = self.yard(a, self.groups[j])
        r = {"ticker": n, "a": a, "b": b, "own": self.ret(j, a, b) if self.live[a, j] else np.nan, "yard": self.ret(y, a, b).mean(), "older": len(y)}
        r["lead"] = r["own"] - r["yard"]
        r["payment_in_window"] = bool(self.cash[b, j] > self.cash[a, j])
        if without is not None:
            z = self.yard(a, self.groups[j], without)
            r["lead2"], r["older2"] = r["own"] - self.ret(z, a, b).mean(), len(z)
        return r


def by_day(c: pd.DataFrame, x: str = "lead", day: str = "day") -> tuple[float, float, int]:
    """Mean with each index day alike, its error from the scatter of the days, number of days."""
    g = c.groupby(day)[x].mean()
    return g.mean(), g.std(ddof=1) / np.sqrt(len(g)), len(g)


def by_paper(c: pd.DataFrame, x: str = "lead", day: str = "day") -> tuple[float, float]:
    """Mean with each paper alike, error allowing for papers of one day moving together."""
    m = c[x].mean()
    e = (c[x] - m).groupby(c[day]).sum()
    k = len(e)
    return m, np.sqrt((e**2).sum() * k / (k - 1)) / len(c)


def ten_year() -> pd.Series:
    """Ten-year par yield of US Treasuries, % a year, to the end of 2021."""
    c = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "ext/ust_gsw/clean/curve.parquet", filters=[("date", "<=", door.LAST), ("curve", "==", "par"), ("maturity", "==", 10)])
    return c.set_index("date").yield_pct.sort_index()
