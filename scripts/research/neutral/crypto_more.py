# ruff: noqa: E501, F403, F405
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from crypto_signals import *  # noqa: F403
from crypto_signals import CFG

P, part = load(sys.argv[1], "2024-12-30"), sys.argv[2]
A, Z = "2021-01-15", "2024-12-29"
S, ok, vol, beta, mkt = signals(P)
R = returns(P)
Zs = {k: z(v) for k, v in S.items()}
EQ = sum(v.fillna(0) for v in Zs.values()).where(ok) / 8
base = book(weights(EQ, vol, beta, ok), P, R).loc[A:Z].net


def show(name, b):
    b = b.loc[A:Z]
    eq = (1 + b.net).cumprod()
    print(f"{name:34s} gross {sr(b.price + b.funding):5.2f} net {sr(b.net):5.2f} 2x {sr(b.net - b.cost):5.2f} t {nwt(b.net):5.2f} "
          f"ret {b.net.mean() * 365:6.1%} vol {b.net.std() * 365**.5:5.1%} dd {(eq / eq.cummax() - 1).min():6.1%} fund {b.funding.mean() * 365:6.1%} "
          f"corr base {b.net.corr(base):5.2f} mkt {b.net.corr(mkt.shift(-1).loc[A:Z]):5.2f} "
          f"{b.net.groupby(b.index.year).apply(sr).round(2).tolist()}", flush=True)


if part == "base":
    show(f"ALL8 {sys.argv[1][-3:]}", book(weights(EQ, vol, beta, ok), P, R))
if part == "young":
    y = CFG["young"]
    c = P["close"]
    names = pd.read_csv(Path(os.environ["QUANTDESK_STORE"]) / "nl_results/crypto_base/dev/coins.csv", parse_dates=["first"])
    spot = names[names.market == "spot"].groupby("asset")["first"].min()
    um = names[names.market == "um"].set_index("coin")
    age = c.notna().cumsum().where(c.notna())
    liquid = (P["quote"].rolling(7, min_periods=5).median() >= 1e7) & P["hs"].notna() & c.notna()
    young = liquid & (age >= y["first_day"]) & (age <= y["last_day"])
    young.loc[:, um["first"].reindex(c.columns) < "2020-02-01"] = False
    sf = um.asset.map(spot).reindex(c.columns)
    since = pd.DataFrame({k: (c.index - f).days if pd.notna(f) else np.zeros(len(c)) for k, f in sf.items()}, index=c.index)
    lr = np.log(c).diff()
    v7 = lr.rolling(30, min_periods=6).std()
    for nm, sel in (("young perpetuals short", young), ("new coins short", young & (since <= y["new_coin_days"])),
                    ("old coin, new perpetual short", young & (since > y["new_coin_days"]))):
        n = sel.sum(axis=1)
        w = (1 / v7).where(sel)
        w = w.div(w.sum(axis=1), axis=0).clip(upper=y["most_a_name"] * 2)
        w = w.where(n >= y["least_names"], 0).fillna(0)
        hedge = (1 / vol).where(ok & ~young & (Zs["mom"].notna()))
        hedge = hedge.div(hedge.sum(axis=1), axis=0).fillna(0)
        h = -w + hedge.mul(w.sum(axis=1), axis=0)
        h = h / 2
        show(nm, book(h, P, R))
        print("   names a day", n.loc[A:Z].groupby(n.loc[A:Z].index.year).mean().round(0).tolist(),
              "days invested", round((w.loc[A:Z].sum(axis=1) > 0).mean(), 2))
if part == "trend":
    t = CFG["trend"]
    c = P["close"]
    sg = sum(np.sign(c / c.shift(k) - 1).fillna(0) for k in t["days"]) / len(t["days"])
    for nm, s in (("trend long and short", sg), ("trend long or flat", sg.clip(lower=0)), ("trend short or flat", sg.clip(upper=0)),
                  ("always long", sg * 0 + 1)):
        w = (s / vol).where(ok).fillna(0)
        w = w.div((1 / vol).where(ok).sum(axis=1), axis=0).fillna(0)
        g = (w * R.fillna(0)).sum(axis=1)
        k = (t["vol_target"] / (g.ewm(span=60, min_periods=40).std() * 365**.5)).shift(2).clip(upper=2)
        show(nm, book(w.mul(k, axis=0).fillna(0), P, R))
