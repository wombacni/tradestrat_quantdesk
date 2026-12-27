# ruff: noqa: E501
"""Second pass: the first pass's futures rules as functions, for any list of markets. Cut at 2021-12-31 on load."""

import numpy as np
import pandas as pd
import yaml
from lib import CUT, HERE, X

P1 = yaml.safe_load((HERE / "plan.yaml").read_text())["T1_trend_futures"]
P2 = yaml.safe_load((HERE / "p2_plan.yaml").read_text())
COST = P1["cost_bp_side"]
LAG = 2


class Panel:
    """Same-contract returns, carry, rolls, volatility and the two monthly signals; same formulas as futures.py."""

    def __init__(self, classes):
        self.kl = pd.Series({m: c for c, ms in classes.items() for m in ms})
        ms = list(self.kl.index)
        raw = pd.read_parquet(X.common.dataset_dir("futures_proxies") / "clean/carver_multiple.parquet",
                              filters=[("date", "<=", CUT), ("market", "in", ms)])
        assert raw.index.max() <= CUT
        ret, carry, roll, price = {}, {}, {}, {}
        for m, d in raw.groupby("market"):
            d = d.drop(columns="market")
            d = d[d.index.day_of_week < 5]
            assert d.index.is_unique
            ret[m] = X.roll_safe_returns(d)
            roll[m] = (d["price_contract"] != d["price_contract"].shift(1)).astype(float)
            mo = [pd.to_numeric(d[c], errors="coerce") for c in ("price_contract", "carry_contract")]
            num = [(v // 10000) * 12 + (v // 100) % 100 for v in mo]
            gap = num[1] - num[0]
            c = (d["price"] - d["carry"]) / d["price"] / gap.where(gap != 0) * 12
            carry[m] = c.where((d["price"] > 0) & (d["carry"] > 0))
            price[m] = d["price"].where(d["price"] > 0)
        R = pd.DataFrame(ret)[ms].sort_index()
        self.listed = R.notna().cumsum() > 0
        self.R0 = R.fillna(0).where(self.listed)
        self.roll = pd.DataFrame(roll)[ms].reindex(R.index).fillna(0)
        self.carry = pd.DataFrame(carry)[ms].reindex(R.index).ffill(limit=5)
        self.price = pd.DataFrame(price)[ms].reindex(R.index).ffill()
        self.vol = (self.R0.ewm(span=60, min_periods=60).std() * 252**0.5).clip(lower=0.02)
        self.ready = (self.R0.notna().cumsum() > 260) & self.vol.notna()
        self.cost = self.kl.map(COST) * 1e-4
        self.cs = self.carry.rolling(63, min_periods=40).mean()
        self.s_carry = np.sign(self.cs).fillna(0)
        self.s_trend = np.sign(np.log1p(self.R0).rolling(252, min_periods=226).sum())
        self.s_long = pd.DataFrame(1.0, R.index, ms)

    def weights(self, signal, ms=None):
        ms = list(ms if ms is not None else self.kl.index)
        kl, ready = self.kl[ms], self.ready[ms]
        s = signal[ms].where(ready)
        n = ready.T.groupby(kl).sum().T
        ncl = (n > 0).sum(axis=1).replace(0, np.nan)
        share = pd.DataFrame({m: 1 / n[kl[m]].replace(0, np.nan) / ncl for m in ms})
        w = (s * share / self.vol[ms]).fillna(0)
        last = pd.Series(w.index, index=w.index).groupby(w.index.to_period("M")).max()
        return w.loc[last.values].reindex(w.index).ffill()

    def unit(self, w):
        g = (w.shift(LAG) * self.R0[w.columns]).sum(axis=1)
        return w.div((g.rolling(252, min_periods=126).std() * 252**0.5).replace(0, np.nan), axis=0).fillna(0)

    def book(self, w, double=1, target=0.10, cost=None):
        """Net excess return and the positions (share of the account) at about ``target`` volatility."""
        ms = list(w.columns)
        cost = self.cost[ms] if cost is None else cost[ms]
        R0 = self.R0[ms]
        pos = w.shift(LAG)
        gross = (pos * R0).sum(axis=1, min_count=1)
        k = (target / (gross.rolling(252, min_periods=126).std() * 252**0.5)).shift(1).clip(upper=30)
        k = k.groupby(k.index.to_period("M")).transform("first")
        p = pos.mul(k, axis=0)
        net = (p * R0).sum(axis=1, min_count=1) - double * self.charge(p, cost)
        return net[k.notna()].loc["1980":], p

    def charge(self, p, cost):
        ms = list(p.columns)
        return (p.diff().abs() * cost[ms]).sum(axis=1) + (p.abs() * self.roll[ms] * 2 * cost[ms]).sum(axis=1)
