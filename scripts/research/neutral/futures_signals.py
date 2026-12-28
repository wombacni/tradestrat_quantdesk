# ruff: noqa: E501, F403, F405
"""Signals and books on futures. Returns within one contract; lag, costs and markets from config/research/neutral.yaml."""
import os
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
CFG = yaml.safe_load((ROOT / "config/research/neutral.yaml").read_text())["futures"]
STORE = Path(os.environ["QUANTDESK_STORE"])
CLS = {m: c for c, ms in CFG["markets"].items() for m in ms}
GROUP = {m: ("com" if c in ("metals", "energy", "ags") else c) for m, c in CLS.items()}
# CFTC contract codes (legacy report, futures only)
COT = {"GOLD": "088691", "SILVER": "084691", "COPPER": "085692", "PLAT": "076651", "PALLAD": "075651", "CRUDE_W": "067651",
       "GAS_US": "023651", "HEATOIL": "022651", "GASOILINE": "111659", "CORN": "002602", "WHEAT": "001602",
       "REDWHEAT": "001612", "SOYBEAN": "005602", "SOYMEAL": "026603", "SOYOIL": "007601", "SUGAR11": "080732",
       "COTTON2": "033661", "COCOA": "073732", "COFFEE": "083731", "LEANHOG": "054642", "LIVECOW": "057642", "FEEDCOW": "061641"}


def months(x):
    v = pd.to_numeric(x, errors="coerce")
    return (v // 10000) * 12 + (v // 100) % 100


def link(p, c, prev_f, prev_fc):
    """Return within one contract; at a roll the new contract's price of the day before is the old forward price."""
    pp, pc = p.shift(1), c.shift(1)
    base = pp.where(c == pc, prev_f.where(c == prev_fc))
    r = p / base - 1
    return r.where((base > 0) & (p > 0))


def load(end, root=None):
    raw = pd.read_parquet(STORE / "ext/futures_proxies/clean/carver_multiple.parquet")
    if "date" in raw.columns:
        raw = raw.set_index("date")
    raw = raw[(raw.index <= end) & raw.market.isin(CLS)]
    out = {k: {} for k in ("ret", "near", "far", "carry", "roll")}
    for m, d in raw.groupby("market"):
        d = d[d.index.dayofweek < 5].sort_index()
        d = d[~d.index.duplicated(keep="last")]
        out["ret"][m] = link(d.price, d.price_contract, d.forward.shift(1), d.forward_contract.shift(1))
        out["roll"][m] = (d.price_contract != d.price_contract.shift(1)).astype(float)
        # second contract on the curve: forward where quoted, else the carry contract; order by delivery month
        both = d.forward.notna() & d.price.notna()
        a = d.forward.where(both, d.carry)
        ac = d.forward_contract.where(both, d.carry_contract)
        r2 = (a / a.shift(1) - 1).where((ac == ac.shift(1)) & (a > 0) & (a.shift(1) > 0))
        r1 = (d.price / d.price.shift(1) - 1).where((d.price_contract == d.price_contract.shift(1)) & (d.price.shift(1) > 0))
        ok = r1.notna() & r2.notna()
        sgn = np.sign(months(ac) - months(d.price_contract))
        nearer = r1.where(sgn > 0, r2)
        further = r2.where(sgn > 0, r1)
        out["near"][m], out["far"][m] = nearer.where(ok & (sgn != 0)), further.where(ok & (sgn != 0))
        gap = months(d.carry_contract) - months(d.price_contract)
        c = (d.price - d.carry) / d.price / gap.where(gap != 0) * 12
        out["carry"][m] = c.where((d.price > 0) & (d.carry > 0))
    idx = pd.DataFrame(out["ret"]).sort_index().index
    return {k: pd.DataFrame(v).reindex(idx) for k, v in out.items()}


def hedging(idx):
    c = pd.read_parquet(STORE / "ext/futures_proxies/clean/cot_legacy.parquet")
    c = c.reset_index() if "report_date" not in c.columns else c
    c["code"] = c.market_code.str.strip().str.zfill(6)
    out = {}
    for m, k in COT.items():
        d = c[c.code == k].drop_duplicates("available", keep="last").set_index("available").sort_index()
        hp = (d.comm_short - d.comm_long) / d.open_interest.replace(0, np.nan)
        s = hp.rolling(52, min_periods=40).mean()
        s.index = s.index.normalize()
        s = s[~s.index.duplicated(keep="last")]
        out[m] = s.reindex(s.index.union(idx)).ffill(limit=30).reindex(idx)
    return pd.DataFrame(out)


def signals(D):
    R = D["ret"]
    live = R.notna().cumsum() > 0
    R0 = R.clip(-0.5, 0.5).fillna(0).where(live)
    L = np.log1p(R0)
    vol = (R0.ewm(span=60, min_periods=60).std() * 252**0.5).clip(lower=0.004)
    s = {}
    com = [m for m in R if GROUP[m] == "com"]
    c = D["carry"].ffill(limit=10)
    ca = c.rolling(21, min_periods=10).mean()
    ca[com] = c[com].rolling(252, min_periods=180).mean()      # a full year takes the season out
    s["carry"] = ca / vol
    s["mom"] = L.rolling(231, min_periods=200).sum().shift(21)
    s["bmom"] = (np.log1p(D["near"].clip(-.5, .5)).fillna(0).rolling(252, min_periods=250).sum()
                 - np.log1p(D["far"].clip(-.5, .5)).fillna(0).rolling(252, min_periods=250).sum())
    s["bmom"] = s["bmom"].where(D["near"].notna().rolling(252, min_periods=250).sum() > 150)
    s["skew"] = -R0.rolling(252, min_periods=230).skew()
    s["value"] = -L.rolling(1260, min_periods=1150).sum()
    mon = L.groupby(L.index.to_period("M")).sum(min_count=15)
    sea = pd.DataFrame({m: mon[m].groupby(mon.index.month).transform(
        lambda x: x.rolling(10, min_periods=5).mean()) for m in mon})
    sea.index = sea.index + 12                                  # known a year before the month it speaks of
    nextm = (L.index + pd.Timedelta(days=10)).to_period("M")    # the month most of the holding time falls in
    x = sea.reindex(nextm)
    x.index = L.index
    s["season"] = x[com]
    s["hedge"] = hedging(L.index).reindex(columns=[m for m in R if m in COT])
    t = sum(np.clip(L.rolling(n, min_periods=int(.9 * n)).sum() / (vol * (n / 252) ** .5), -2, 2) for n in (21, 63, 252)) / 3
    s["trend"] = t
    ready = live & (R0.notna().cumsum() > 260) & vol.notna()
    return {k: v.where(ready.reindex(columns=v.columns)) for k, v in s.items()}, vol, R0


def neutral(sig, vol):
    """Within each group: ranks centred on zero, scaled to one unit of gross risk, inverse volatility; groups equal."""
    out = []
    g = pd.Series({m: GROUP[m] for m in sig.columns})
    for _, ms in g.groupby(g):
        x = sig[ms.index]
        k = x.notna().sum(axis=1)
        z = x.rank(axis=1).sub((k + 1) / 2, axis=0)
        z = z.div(z.abs().sum(axis=1).replace(0, np.nan), axis=0).where(k >= 5)
        out.append(z)
    z = pd.concat(out, axis=1)
    n = sum(o.notna().any(axis=1).astype(int) for o in out).replace(0, np.nan)
    return z.div(n, axis=0).reindex(columns=vol.columns) / vol


def directional(sig, vol):
    g = pd.Series({m: CLS[m] for m in sig.columns})
    n = sig.notna().T.groupby(g).sum().T
    ncl = (n > 0).sum(axis=1).replace(0, np.nan)
    share = pd.DataFrame({m: 1 / n[g[m]].replace(0, np.nan) / ncl for m in sig.columns})
    return sig * share / vol


def tranche(w):
    last = pd.Series(w.index, index=w.index).groupby(w.index.to_period(CFG["decide"])).max()
    k = w.fillna(0).loc[last.values].rolling(CFG["tranches"], min_periods=1).mean()
    return k.reindex(w.index).ffill()


def banded(w, vol, band):
    """Weekly targets; a market is traded only when its risk is off target by ``band`` mean positions."""
    last = pd.Series(w.index, index=w.index).groupby(w.index.to_period(CFG["decide"])).max()
    k, v = w.loc[last.values].fillna(0).to_numpy(), vol.loc[last.values].to_numpy()
    cur, out = np.zeros(k.shape[1]), np.zeros_like(k)
    for t in range(len(k)):
        risk = np.abs(k[t] * v[t])
        size = np.nansum(risk) / max((risk > 0).sum(), 1)
        go = ~(np.abs((k[t] - cur) * v[t]) <= band * size)
        cur = np.where(go, k[t], cur)
        out[t] = cur
    return pd.DataFrame(out, last.values, w.columns).reindex(w.index).ffill()


def book(w, D, R0, lag=None, mult=1.0, target=None, flat=False):
    lag, target = lag or CFG["lag"], target or CFG["target_vol"]
    tick = {} if flat else CFG["cost_bond_bp"]
    cost = pd.Series({m: tick.get(m, CFG["cost_bp_side"][CLS[m]]) * 1e-4 for m in w.columns})
    pos = w.shift(lag)
    raw = (pos * R0).sum(axis=1, min_count=1)
    raw = raw.where(pos.abs().sum(axis=1) > 0)
    k = (target / (raw.ewm(span=126, min_periods=100).std() * 252**.5)).shift(1)
    k = k.groupby(k.index.to_period("M")).transform("first")
    p = pos.mul(k, axis=0)
    c = (p.diff().abs() * cost).sum(axis=1) + (p.abs() * D["roll"].fillna(0) * 2 * cost).sum(axis=1)
    return ((p * R0).sum(axis=1) - mult * c).where(k.notna()), p, c


def sr(r):
    r = r.dropna()
    return r.mean() / r.std() * 252**.5 if len(r) > 100 else np.nan


def tstat(r):
    m = r.dropna().resample("ME").sum()
    return m.mean() / m.std() * len(m) ** .5
