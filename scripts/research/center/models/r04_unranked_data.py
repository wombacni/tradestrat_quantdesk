# ruff: noqa: E501, E402
"""models-r04: are the inputs there for the Binance perpetuals the rule never ranked? A count at 00:00 UTC. No price is opened (only whether a
half-spread, open interest or an account ratio exists), no return, no forecast value.

List: the parent's own conditions of size asked of the PERPETUAL (30 full days, median 5 million dollars, at most 2% silent hours of 720, 5,000 trades a
day), 60 days of trading, not in the parent's step 1 that day, not among the sister's 60 (10 million, 60 days, half-spread)."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "week_rank_v2")]
import v2_raw as raw
import v2_settings as v2
import wr_inputs as wi
from crypto_base import tables

S = Path(os.environ["QUANTDESK_STORE"]) / "nl_results"
NEW = S / "center/ml_coin_week_rank_v2/read/tables"
cfg = v2.config()


def daily(x, how):                                             # coin x hour -> day x coin, days end at 00:00
    y = np.asarray(x).reshape(len(x), -1, 24)
    return (y.sum(axis=2) if how == "sum" else y[:, :, 23]).T


def load(name, how, bool_=False):
    a = tables.grid("um", 60).searchsorted(pd.Timestamp("2021-07-01"), side="right")
    z = len(tables.grid("um", 60))
    old = wi.table("um", name)[:, a:z] if (wi.folder() / "um_60" / f"{name}.npy").exists() else raw.stored_columns("um", a, z, (name,))[name]
    new = np.load(NEW / f"um_{name}.npy", mmap_mode="r")
    f = (lambda v: np.isfinite(v).astype(np.float32)) if bool_ else np.nan_to_num
    o, n = daily(f(np.asarray(old)), how), daily(f(np.asarray(new)), how)
    out = np.zeros((len(o) + len(n), len(new)), np.float64)
    out[:len(o), :o.shape[1]], out[len(o):] = o, n
    return pd.DataFrame(out)


c = pd.read_csv(NEW / "um_coins.csv", dtype=str, keep_default_na=False)
q, tr = load("quote", "sum"), load("trades", "sum")
days = pd.date_range("2021-07-02", periods=len(q))             # label: the midnight at which the day ended
a = tables.grid("um", 60).searchsorted(pd.Timestamp("2021-07-01"), side="right")
on = lambda x: (np.nan_to_num(np.asarray(x)) > 0).astype(np.float32)  # noqa: E731
so, sn = daily(on(wi.table("um", "trades")[:, a:]), "sum"), daily(on(np.load(NEW / "um_trades.npy", mmap_mode="r")), "sum")
hours = np.zeros(q.shape)
hours[:len(so), :so.shape[1]], hours[len(so):] = so, sn
hours = pd.DataFrame(hours)
live = hours > 0
r30 = lambda x: x.rolling(30, min_periods=30)  # noqa: E731
size = live & (r30(live.astype(float)).sum() == 30) & (r30(q).median() >= 5e6) & (r30(tr).median() >= 5000) & (720 - r30(hours).sum() <= .02 * 720)
old60 = live.cumsum() >= 60
hs = load("hs", "last", True) > 0
have = {k: load(k, "last", True) > 0 for k in tables.METRICS}
fund = load("funding", "sum") != 0
sis = live & old60 & (r30(q).median() >= 10e6) & hs
sis &= r30(q).median().where(sis).rank(axis=1, ascending=False) <= 60
ranked = np.zeros(q.shape, dtype=bool)
um_of = {}
for f in (S / "crypto_models/run/forecasts.npz", S / "center/ml_coin_week_rank_v2/read/forecasts.npz"):
    z = np.load(f, allow_pickle=True)
    t, keep = pd.DatetimeIndex(z["times"])[z["m"]], None
    keep = t.hour == 0
    at = days.get_indexer(t[keep])
    asset = pd.Series([str(n).split("/")[1] for n in z["names"]])[z["i"][keep]].to_numpy()
    d = pd.DataFrame({"d": at, "asset": asset}).query("d >= 0").drop_duplicates()
    m = d.merge(pd.DataFrame({"asset": c.asset, "k": np.arange(len(c))}), on="asset")
    ranked[m.d, m.k] = True
ranked = pd.DataFrame(ranked)
lst = size & old60 & ~ranked & ~sis
before = ranked.astype(float).rolling(7, min_periods=1).max() > 0
after = ranked[::-1].astype(float).rolling(8, min_periods=1).max()[::-1] > 0
want = lst & hs
spot = set(pd.read_csv(NEW / "spot_coins.csv", dtype=str, keep_default_na=False).asset)
nospot = ~c.asset.isin(spot).to_numpy()
sig = {"funding": r30(live.astype(float)).sum() == 30, "oi": have["oi"] & have["oi"].shift(7, fill_value=False),
       "crowd": have["ls_all"].astype(float).rolling(3, min_periods=1).max() > 0, "top": (have["ls_all"] & have["ls_top"]).astype(float).rolling(3, min_periods=1).max() > 0}
T = pd.DataFrame({"size and 60 days": (size & old60).sum(axis=1), "list": lst.sum(axis=1), "without half-spread": (lst & ~hs).sum(axis=1), "kept": want.sum(axis=1), "no spot at all": (want & nospot).sum(axis=1),
                  "in parent's list in the 7 days before": (want & before).sum(axis=1), "in the 7 days after": (want & after).sum(axis=1), "free of both": (want & ~before).sum(axis=1)})
for k, x in sig.items():
    T[f"has {k}"] = (want & x).sum(axis=1) / want.sum(axis=1).clip(lower=1)
T.index = days
T = T.loc["2022-01-01":"2026-11-30"]
print(T.groupby(T.index.to_period("Q")).agg({k: "median" if "has" not in k else "mean" for k in T}).round(2).to_string())
print("lowest a day by year, kept and not before:", T["free of both"].groupby(T.index.year).min().to_dict(), "days below 20", (T["free of both"] < 20).groupby(T.index.year).sum().to_dict())
print("funding zero on live days of the list", float(((want & ~fund).sum().sum()) / want.sum().sum()))
W = want.loc[(days >= "2022-01-01") & (days <= "2026-11-30")]
g = W.groupby(pd.Series(c.asset.to_numpy(), index=W.columns), axis=1).any() if False else W.T.groupby(c.asset.to_numpy()).any().T
print("two contracts of an asset on one day:", int((W.T.groupby(c.asset.to_numpy()).sum().T > 1).sum().sum()), "| different coins", int(g.any().sum()))
names = c.asset[W.any().to_numpy()].tolist()
print(sorted(set(names)))
