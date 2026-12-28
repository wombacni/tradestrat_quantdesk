# ruff: noqa: E501
"""models-r02, first question: what do the stored forecasts of crypto_models cost to trade long and short on perpetuals?

NO RETURN OF ANY BOOK IS COMPUTED. Read: forecasts, eligibility, dollar volume, half-spreads, funding, and past prices (for each
coin's own past volatility and beta, and the eight signals of coin_neutral). The edge comes from the published models.csv alone.
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd

S = Path(os.environ["QUANTDESK_STORE"]) / "nl_results"
B = S / "crypto_base/dev"
OUT = S / "center/ml_coin_rank_ls"
START = pd.Timestamp("2020-01-01")
FIRST, LAST = pd.Timestamp("2022-01-01"), pd.Timestamp("2024-12-31")


def rk(x):
    n = np.isfinite(x).sum(1, keepdims=True)
    return 2 * (pd.DataFrame(x).rank(axis=1).to_numpy() - 1) / np.maximum(n - 1, 1) - 1


def corr(a, b):
    k = np.isfinite(a) & np.isfinite(b)
    a, b = rk(np.where(k, a, np.nan)), rk(np.where(k, b, np.nan))
    a, b = a - np.nanmean(a, 1, keepdims=True), b - np.nanmean(b, 1, keepdims=True)
    with np.errstate(all="ignore"):
        return float(np.nanmean(np.nansum(a * b, 1) / np.sqrt(np.nansum(a * a, 1) * np.nansum(b * b, 1))))


def flat(z, vol, beta):
    """Rank of the forecast less what ranks of volatility, its square and beta explain."""
    y, out = rk(z), np.full(z.shape, np.nan)
    v, b = np.nan_to_num(rk(np.where(np.isfinite(z), vol, np.nan))), np.nan_to_num(rk(np.where(np.isfinite(z), beta, np.nan)))
    for t in range(len(z)):
        k = np.isfinite(y[t])
        if k.sum() >= 20:
            a = np.column_stack([np.ones(k.sum()), v[t, k], v[t, k] ** 2, b[t, k]])
            out[t, k] = y[t, k] - a @ np.linalg.lstsq(a, y[t, k], rcond=None)[0]
    return out


def fifths(n):
    """Equal weights: +1 spread over the best fifth, -1 over the worst (gross 2)."""
    r = rk(n)
    r = np.where(np.isfinite(r), r, 0)
    up, lo = r > .6, r < -.6
    return up / np.maximum(up.sum(1, keepdims=True), 1) - lo / np.maximum(lo.sum(1, keepdims=True), 1)


def slices(w, n):
    """n equal parts, each renewed every n days: the mean of the last n targets."""
    c = np.cumsum(np.vstack([np.zeros((n, w.shape[1])), w]), 0)
    return (c[n:] - c[:-n]) / n


def partial(w, a):
    h, cur = np.zeros_like(w), np.zeros(w.shape[1])
    for t in range(len(w)):
        cur = cur + a * (w[t] - cur)
        h[t] = cur
    return h


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f = np.load(S / "crypto_models/run/forecasts.npz")
    times = pd.DatetimeIndex(f["times"])
    coins = pd.read_csv(B / "coins.csv", dtype=str, keep_default_na=False)
    um = coins[coins.market == "um"].reset_index(drop=True)
    names, m, i = f["names"], f["m"], f["i"]
    days = pd.DatetimeIndex([t for t in times if t.hour == 0 and FIRST <= t <= LAST])
    at = pd.Series(-1, index=np.arange(len(times)))
    at[times.get_indexer(days)] = np.arange(len(days))
    d = at.to_numpy()[m]
    k = d >= 0
    d, i = d[k], i[k]
    shape = (len(days), len(names))
    Z = {}
    for sch in ("monthly", "yearly"):
        for h, c in ((24, 1), (168, 2)):
            for mod in ("M0", "M1", "M2"):
                a = np.full(shape, np.nan)
                a[d, i] = f[f"{sch} {mod}"][k][:, c]
                Z[sch, mod, h] = a
            Z[sch, "M3", h] = np.mean([rk(Z[sch, q, h]) for q in ("M0", "M1", "M2")], 0)
    use = np.isfinite(Z["monthly", "M3", 168])
    # the perpetual of each coin, at row r of the hourly tables (hour that ends at 00:00); the most traded one if several
    get = {q: np.load(B / f"um_60/{q}.npy", mmap_mode="r") for q in ("close", "quote", "funding", "hs", "trades", "buy")}
    n_um, T = get["close"].shape
    um_start = pd.Timestamp("2025-01-01") - pd.Timedelta(hours=T)
    row = ((days - um_start) / pd.Timedelta(hours=1)).astype(int).to_numpy() - 1
    dayq = pd.DataFrame(np.nan_to_num(np.asarray(get["quote"])).reshape(n_um, -1, 24).sum(2).T)
    med = dayq.rolling(30, min_periods=20).median().to_numpy()
    dd = row // 24
    asset = np.array([x.split("/")[1] for x in names])
    pick = np.full(shape, -1)
    for a in np.unique(asset):
        js = np.flatnonzero(um.asset.to_numpy() == a)
        cs = np.flatnonzero(asset == a)
        best = np.full(len(days), -1.0)
        for j in js:
            tr = np.nan_to_num(np.asarray(get["trades"][j]))
            cum = np.r_[0, np.cumsum(tr > 0)]
            live = (cum[row + 1] - cum[row - 23]) > 0
            v = np.where(live, np.nan_to_num(med[dd, j]), -1.0)
            b = v > best
            pick[np.ix_(np.flatnonzero(b), cs)] = j
            best = np.where(b, v, best)
    have = use & (pick >= 0)
    r2 = np.broadcast_to(row[:, None], shape)
    def at_(q):
        x = np.full(shape, np.nan)
        x[have] = np.asarray(get[q])[pick[have], r2[have]]
        return x
    hs = at_("hs")
    cf = np.nancumsum(np.nan_to_num(np.asarray(get["funding"])), axis=1)
    fund = np.full(shape, np.nan)                       # mean a day over the past 7 days, known at the decision
    fund[have] = (cf[pick[have], r2[have]] - cf[pick[have], r2[have] - 168]) / 7
    volu = np.full(shape, np.nan)
    volu[have] = med[np.broadcast_to(dd[:, None], shape)[have], pick[have]]
    # own past volatility and beta from daily closes of the spot coin
    sc = np.load(B / "spot_60/close.npy", mmap_mode="r")
    spot = coins[coins.market == "spot"].reset_index(drop=True)
    col = pd.Series(np.arange(len(spot)), index=spot.coin)[list(names)].to_numpy()
    st = pd.Timestamp("2025-01-01") - pd.Timedelta(hours=sc.shape[1])
    rs = ((days - st) / pd.Timedelta(hours=1)).astype(int).to_numpy() - 1
    all_ = np.arange(rs[0] - 24 * 100, rs[-1] + 1, 24)
    px = pd.DataFrame(np.asarray(sc)[col][:, all_].T).ffill(limit=2)
    ret = np.log(px).diff()
    vol = ret.rolling(30, min_periods=20).std()
    mk = ret.mean(axis=1)
    cov = ret.mul(mk, axis=0).rolling(60, min_periods=30).mean() - ret.rolling(60, min_periods=30).mean().mul(mk.rolling(60, min_periods=30).mean(), axis=0)
    beta = (cov.div(mk.rolling(60, min_periods=30).var(), axis=0) * .75 + .25).clip(0, 3)
    vol, beta = vol.to_numpy()[100:], beta.to_numpy()[100:]
    yr = days.year.to_numpy()
    # ---------------------------------------------------------------- coverage
    rank60 = pd.DataFrame(np.where(have, volu, np.nan)).rank(axis=1, ascending=False).to_numpy()
    sets = {"spot, all eligible": use, "with a live perpetual": have, "perpetual, 10M a day": have & (volu >= 1e7),
            "60 largest perpetuals": have & (volu >= 1e7) & (rank60 <= 60)}
    print("COINS A DAY by year")
    print(pd.DataFrame({q: pd.Series(v.sum(1)).groupby(yr).mean() for q, v in sets.items()}).round(0).T.to_string())
    rows = []
    for name, U in sets.items():
        if name.startswith("spot"):
            continue
        for sch in ("monthly", "yearly"):
            for mod, h in (("M1", 24), ("M3", 24), ("M1", 168), ("M2", 168), ("M3", 168)):
                n = flat(np.where(U, Z[sch, mod, h], np.nan), vol, beta)
                w = fifths(n)
                forms = {"whole target daily": w, "7 daily parts": slices(w, 7), "a seventh of the way": partial(w, 1 / 7)}
                ac = [corr(n[:-q], n[q:]) for q in (1, 7, 28)]
                for fm, x in forms.items():
                    if h == 24 and fm == "7 daily parts":
                        continue
                    tr = np.abs(np.diff(x, axis=0))
                    side = 5e-4 + np.nan_to_num(hs[1:], nan=20e-4)
                    cost = (tr * side).sum(1)
                    fu = np.nan_to_num(fund)
                    rows.append({"universe": name, "fits": sch, "model": mod, "h": h, "form": fm, "ac1": ac[0], "ac7": ac[1], "ac28": ac[2],
                                 "gross": np.abs(x).sum(1).mean(), "traded_day": tr.sum(1).mean(),
                                 "bp_a_side": 1e4 * cost.sum() / tr.sum(), "cost_bp_day": 1e4 * cost.mean(),
                                 "hs_long": 1e4 * (np.maximum(x, 0) * np.nan_to_num(hs)).sum() / np.maximum(x, 0).sum(),
                                 "hs_short": 1e4 * (np.maximum(-x, 0) * np.nan_to_num(hs)).sum() / np.maximum(-x, 0).sum(),
                                 "fund_long_bp_day": 1e4 * (np.maximum(x, 0) * fu).sum(1).mean(),
                                 "fund_short_bp_day": 1e4 * (np.maximum(-x, 0) * fu).sum(1).mean(),
                                 "largest_weight": np.abs(x).max(1).mean()})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "arithmetic.csv", index=False)
    pd.set_option("display.width", 260)
    print(t.round(3).to_string(index=False))
    # ------------------------------------------- how much of it is the eight signals of coin_neutral (its daily panel)
    np.savez(OUT / "tables.npz", use=use, have=have, volu=volu, hs=hs, fund=fund, vol=vol, beta=beta, pick=pick, days=days.to_numpy(), names=names)
    print("half-spread bp, median of coins with a perpetual by year", {int(y): round(float(np.nanmedian(hs[yr == y]) * 1e4), 2) for y in (2022, 2023, 2024)})


if __name__ == "__main__":
    main()
