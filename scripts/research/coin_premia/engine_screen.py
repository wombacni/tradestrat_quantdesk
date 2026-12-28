# ruff: noqa: E501
"""The best paid pair of each coin among spot, Binance and Bybit perpetuals. Settings: coin_premia.yaml, `engine`.

Decided with data to 00:00 of d-1, filled at 00:00 of d (lag 1). Results are on the capital, excess over T-bills.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from venues_screen import CFG, PANEL, load, nwt, sr

STORE = Path(os.environ["QUANTDESK_STORE"])
E = CFG["engine"]
PAIRS = [("spot", "bn"), ("spot", "by"), ("bn", "by"), ("by", "bn")]             # long leg, short leg


def data(end: str) -> dict:
    P = load(end)
    days, names = P["bn_close"].index, P["bn_close"].columns
    D = STORE / "nl_results/crypto_base/dev"
    c = pd.read_csv(D / "coins.csv")
    sp, um = c[c.market == "spot"].reset_index(drop=True), c[c.market == "um"]
    T = np.load(D / "um_60/close.npy", mmap_mode="r").shape[1]
    grid = pd.date_range("2020-01-02", periods=T // 24)
    asset = dict(zip(um.symbol, um.asset, strict=True))
    px, usd, hs = {}, {}, {}
    arr = {k: np.load(D / f"spot_60/{k}.npy", mmap_mode="r") for k in ("close", "quote", "hs")}
    for n in names:
        row = sp.index[sp.asset == asset.get(n)]
        if len(row):
            i = row[-1]
            px[n] = pd.Series(np.asarray(arr["close"][i, -T:])[23::24].astype(float), grid)
            usd[n] = pd.Series(np.nansum(np.asarray(arr["quote"][i, -T:]).reshape(-1, 24), axis=1), grid)
            hs[n] = pd.Series(np.asarray(arr["hs"][i, -T:])[23::24].astype(float), grid)
    P["spot_close"], P["spot_quote"], h = (pd.DataFrame(x).reindex(index=days, columns=names) for x in (px, usd, hs))
    P["spot_funding_day"] = P["spot_close"] * 0
    m = pd.read_parquet(PANEL / "hs.parquet").reindex(index=days, columns=names).ffill(limit=5).fillna(20e-4)
    f = {k: v * 1e-4 for k, v in E["fee_bp"].items()}
    P["side"] = {"spot": h.ffill(limit=5).fillna(20e-4) + f["spot"], "bn": m + f["binance"], "by": m * E["bybit_spread_over_binance"] + f["bybit"]}
    bill = pd.read_csv(STORE / "meta/rates.csv", parse_dates=["date"]).set_index("date").dtb3 / 100
    P["bill"] = bill.reindex(days.union(bill.index)).ffill().reindex(days)
    return P


def run(P: dict, pairs=PAIRS, mult: float = 1.0, lag: int = 1, **over) -> pd.DataFrame:
    e = {**E, **over}
    days = P["bn_close"].index
    bill = P["bill"].to_numpy()
    n30 = CFG["venues"]["universe"]
    ok = {x: ((P[f"{x}_quote"].rolling(n30["median_days"]).median() >= n30["least_usd_day"]) & P[f"{x}_close"].notna()).to_numpy() for x in ("spot", "bn", "by")}
    mean = {x: (P[f"{x}_funding_day"].rolling(e["signal_days"]).mean() * 365).to_numpy() for x in ("spot", "bn", "by")}
    near = {}
    for a, b in (("spot", "bn"), ("spot", "by"), ("bn", "by")):
        g = (np.log(P[f"{a}_close"] / P[f"{b}_close"])).diff().abs().rolling(30, min_periods=20).max()
        near[a, b] = near[b, a] = (g < 0.25).to_numpy()                           # the same coin on both sides
    side = {k: v.to_numpy() * mult for k, v in P["side"].items()}
    cap = {x: e["money"]["spot_leg" if x == "spot" else "perp_leg"] for x in ("spot", "bn", "by")}
    fund, trip, use, may = [], [], [], []
    for a, b in pairs:
        u = cap[a] + cap[b]
        fund.append((mean[b] - mean[a]) / u)
        trip.append(2 * (side[a] + side[b]) / u)
        use.append(u)
        may.append(ok[a] & ok[b] & near[a, b])
    fund, trip, may = (np.array(x) for x in (fund, trip, may))
    fund = np.where(np.isfinite(fund), fund, -9)
    use = np.array(use)
    net = fund - trip * 365 / e["hold_days"] - bill[None, :, None]
    K, T, N = fund.shape
    state = np.full((T, N), -1)
    j = np.arange(N)
    for t in range(1, T):
        old = state[t - 1].copy()
        live = old >= 0
        live &= np.where(live, may[np.maximum(old, 0), t, j] & (fund[np.maximum(old, 0), t, j] * use[np.maximum(old, 0)] > e["exit_apr"]), False)
        cand = np.where(may[:, t], net[:, t], -9)
        best = cand.argmax(axis=0)
        val = cand[best, j]
        enter = ~live & (val > e["enter_net_apr"])
        keep_val = fund[np.maximum(old, 0), t, j] - bill[t]
        swap = live & (best != old) & (val - trip[np.maximum(old, 0), t, j] / 2 * 365 / e["hold_days"] > keep_val)
        state[t] = np.where(enter | swap, best, np.where(live, old, -1))
    n = (state >= 0).sum(axis=1)
    w = np.where(n > 0, np.minimum(e["most_a_coin"], 1 / np.maximum(n, 1)), 0)     # capital a coin
    r = {x: (P[f"{x}_close"].ffill(limit=3).shift(-1) / P[f"{x}_close"].ffill(limit=3) - 1).fillna(0).to_numpy() for x in ("spot", "bn", "by")}
    f1 = {x: P[f"{x}_funding_day"].shift(-1).fillna(0).to_numpy() for x in ("spot", "bn", "by")}
    legs = {x: np.zeros((T, N)) for x in ("spot", "bn", "by")}
    used = np.zeros(T)
    for k, (a, b) in enumerate(pairs):
        d = (state == k) * w[:, None] / use[k]
        legs[a] += d
        legs[b] -= d
        used += (state == k).sum(axis=1) * w
    out = {k: np.zeros(T) for k in ("price", "funding", "cost")}
    for x, h in legs.items():
        h = np.vstack([np.zeros((lag, N)), h[:-lag]])
        out["price"] += (h * r[x]).sum(axis=1)
        out["funding"] -= (h * f1[x]).sum(axis=1)
        out["cost"] += (np.abs(np.diff(h, axis=0, prepend=np.zeros((1, N)))) * side[x]).sum(axis=1)
    used = np.concatenate([np.zeros(lag), used[:-lag]])
    out["net"] = out["price"] + out["funding"] - out["cost"] - used * bill / 365   # excess: money in pairs earns no bills
    out |= {"used": used, "names": n, "spot": np.abs(np.vstack([np.zeros((lag, N)), legs["spot"][:-lag]])).sum(axis=1)}
    return pd.DataFrame(out, index=days).iloc[45:-1]


def main() -> None:
    P = data(CFG["periods"]["dev"][1])
    rows, V = [], PAIRS[2:]
    tests = {"engine": {}, "double costs": {"mult": 2}, "a day later": {"lag": 2}, "only between exchanges": {"pairs": V},
             "only spot against perpetual": {"pairs": PAIRS[:2]}, "enter 5%": {"enter_net_apr": 0.05}, "enter 20%": {"enter_net_apr": 0.20},
             "signal 7": {"signal_days": 7}, "signal 28": {"signal_days": 28}, "hold 14": {"hold_days": 14}, "hold 60": {"hold_days": 60},
             "between, double": {"pairs": V, "mult": 2}}
    for k, a in tests.items():
        b = run(P, **a)
        eq = b.net.cumsum()
        rows.append({"book": k, "sharpe": sr(b.net), "t": nwt(b.net, 30), "net_yr": b.net.mean() * 365, "fund": b.funding.mean() * 365,
                     "price": b.price.mean() * 365, "cost": b.cost.mean() * 365, "vol": b.net.std() * 365**0.5, "worst": b.net.min(),
                     "maxloss": (eq - eq.cummax()).min(), "used": b.used.mean(), "names": b.names.mean(),
                     **{str(y): g.sum() for y, g in b.net.groupby(b.index.year)}})
        if k == "engine":
            b.to_parquet(STORE / "nl_results/coin_neutral/engine_dev.parquet")
    pd.set_option("display.width", 220)
    print(pd.DataFrame(rows).round(3).to_string(index=False))


if __name__ == "__main__":
    sys.exit(main())
