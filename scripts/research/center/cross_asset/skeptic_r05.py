# ruff: noqa: E501
"""cross_asset-r05, the skeptic: the coin account hour by hour. Positions of the three books in coins, netted in one account, marked every
hour; how deep the account falls inside a day, what the maintenance margin takes, what a lost hedge costs. The mean of each book's hourly
money is taken out before anything is added up: margin and swings only, no return of a joint book.

    python skeptic_r05.py SCRATCH          SCRATCH/{read,check} from models/skeptic/r02_read_build.py
"""
import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
R = Path(os.environ["QUANTDESK_STORE"]) / "nl_results"
sys.path[:0] = [str(ROOT / "scripts/research" / x) for x in ("neutral", "coin_premia", "center/models/week_rank", "center/models/week_rank_v2")]
import crypto_books as c  # noqa: E402
import read as cp  # noqa: E402
import v2_engine  # noqa: E402, F401

SCR = Path(sys.argv[1])
SPAN = {"check": ("2022-01-08", "2024-12-31"), "read": ("2025-01-08", "2026-11-30")}
H = pd.Timedelta(hours=1)
STAKE, ACC = .20, .10


def trend_weights():
    out = {}
    for h in c.FI["hours"]:
        P = c.load(R / f"coin_neutral/panel/h{h:02d}", "2026-12-24")
        out[h] = c.scaled(c.raw_weights(P)[0]["trend"], P, c.returns(P)) / 4
    return out


def america_weights():
    am = []
    for end, folder, a, b in (("2024-12-31", "daily", "2021-04-01", "2024-12-29"), ("2026-12-24", "daily_full", "2025-01-01", "2026-12-21")):
        P = cp.load(cp.PANEL, end)
        _, ok, vol, beta, _ = cp.signals(P)
        _, Z = cp.reg.four(P, ok, folder)
        s = (Z["us_premium"].fillna(0) + Z["us_share"].fillna(0)).where(Z["us_premium"].notna())
        F = cp.CFG["final"]["regions"]
        am.append(cp.banded(cp.scaled(cp.weights(s, vol, beta, ok & s.notna()), P, cp.returns(P)), ok, F["rate"], F["band"]).loc[a:b])
    return {0: pd.concat(am).fillna(0)}


def by_symbol(which):
    """Hourly marks, highs and lows by symbol: of the columns of one symbol the one that trades in the hour."""
    with (SCR / which / "market.pkl").open("rb") as f:
        m = pickle.load(f)
    with (SCR / which / "coins.pkl").open("rb") as f:
        coins = pickle.load(f)["um"]
    syms = pd.Index(sorted(set(coins.symbol)))
    col = syms.get_indexer(coins.symbol)
    n = len(m.times)
    X = {k: np.full((n, len(syms)), np.nan, "float32") for k in ("close", "high", "low")}
    src = {"close": m.mark, "high": m.high, "low": m.low}
    for i, j in enumerate(col):
        on = m.traded[:, i]
        for k in X:
            X[k][on, j] = src[k][on, i]
    mark = pd.DataFrame(X["close"]).ffill().to_numpy()
    hi, lo = (np.where(np.isfinite(X[k]), X[k], mark) for k in ("high", "low"))
    return m, col, syms, mark, hi, lo


def rank_units(which, m, col, n_sym):
    """Net units by hour and symbol per 1 of the book's equity at the last monthly reset; lost stakes apart."""
    with (SCR / which / "stakes.pkl").open("rb") as f:
        b = pickle.load(f)["book"]
    U = np.zeros((len(m.times) + 1, n_sym))
    d = b.deals
    np.add.at(U, (d.entry.to_numpy(), col[d.coin]), d.units)
    np.add.at(U, (d.exit.to_numpy(), col[d.coin]), -d.units)
    return b, U.cumsum(axis=0)[:-1]


def weight_units(W, times, syms, mark):
    """Units held at the close of each bar for books that are given as weights a day; filled one hour after the decision."""
    U = np.zeros((len(times), len(syms)))
    for h, w in W.items():
        col = syms.get_indexer([x.split("#")[0] for x in w.columns])
        x = np.zeros((len(w), len(syms)))
        np.add.at(x.T, col[col >= 0], np.nan_to_num(w.to_numpy()[:, col >= 0]).T)
        fill = pd.DatetimeIndex(w.index.normalize()) + (h + 1) * H
        at = times.searchsorted(fill, side="right") - 1               # last row whose bar has ended at the fill
        for k in range(len(fill)):
            a, z = at[k], (at[k + 1] if k + 1 < len(fill) else min(at[k] + 24, len(times)))
            if a < 0 or times[a] != fill[k]:
                continue
            p = mark[a]
            U[a:z] += np.nan_to_num(np.where(x[k] != 0, x[k] / p, 0.0))    # row a: bought at its close, first money in row a+1
    return U


def main():
    TW, AW = trend_weights(), america_weights()
    keep = []
    for which, (a, z) in SPAN.items():
        m, col, syms, mark, hi, lo = by_symbol(which)
        t = m.times
        b, ur = rank_units(which, m, col, len(syms))
        # the stake starts anew at the first hour after 21:00 UTC on the first weekday of a month (the first session, near enough)
        first = pd.date_range(pd.Timestamp(a) - pd.offsets.MonthBegin(1), z, freq="BMS") + 21 * H
        r = np.maximum(t.searchsorted(first), 0)
        reset = np.zeros(len(t), int)
        for x in r:
            reset[x:] = x
        day = ((t - H).normalize() - b.days[0]).days.to_numpy()
        eq = np.r_[1.0, b.equity][np.clip(day, 0, len(b.days))]        # equity at the day's start, near enough for the size
        ur = ur / eq[reset][:, None]
        U = {"rank": ur, "trend": weight_units(TW, t, syms, mark), "america": weight_units(AW, t, syms, mark)}
        M = np.nan_to_num(mark)
        dp = np.vstack([np.zeros(M.shape[1]), np.diff(M, axis=0)])
        on = np.asarray((t > pd.Timestamp(a)) & (t <= pd.Timestamp(z) + 24 * H))
        money, G = {}, {}
        for k, u in U.items():
            held = np.vstack([np.zeros(u.shape[1]), u[:-1]]) if k != "rank" else u     # rank: units of the bar itself (entered at its open)
            money[k] = (held * dp).sum(axis=1)
            U[k] = held
            G[k] = (np.abs(held) * M).sum(axis=1)
        mo = pd.DataFrame(money, t)[on]
        g = pd.DataFrame(G, t)[on]
        net = STAKE * (U["rank"] + U["trend"] + U["america"])
        value = np.abs(net) * M
        bad = np.where(net > 0, net * (M - np.nan_to_num(lo)), net * (M - np.nan_to_num(hi)))   # how much worse than the close at each coin's own worst minute
        keep.append(pd.DataFrame({**{k: mo[k] for k in mo}, **{f"g_{k}": g[k] for k in g}, "net_gross": value.sum(axis=1)[on], "worse": np.maximum(bad, 0).sum(axis=1)[on],
                                  "short_most": np.where(net < 0, value, 0).max(axis=1)[on], "short_all": np.where(net < 0, value, 0).sum(axis=1)[on],
                                  "long_most": np.where(net > 0, value, 0).max(axis=1)[on], "reset": reset[on]}, index=t[on]).assign(span=which))
        # check of the rebuild: single books against the saved daily series, links only
        s = mo.groupby((mo.index - H).normalize()).sum()
        saved = pd.read_parquet(R / "center/ml_coin_week_rank_v2/daily_check_and_read.parquet")
        saved = saved[saved.form == "stakes"].set_index("date").net
        tr = pd.read_parquet(R / "coin_neutral/books.parquet").trend
        print(which, "rebuild: link of the day's price money with the saved series: rank", round(s["rank"].corr(saved), 4), "trend", round(s.trend.corr(tr), 3))
        # 10 October 2025
        if which == "read":
            for k in U:
                for end in ("2025-10-10 21:00", "2025-10-10 22:00"):
                    i = t.get_loc(pd.Timestamp(end))
                    p0, u = M[i - 1], U[k][i]
                    print("  hour to", end[-5:], k, "% of a stake: longs held", round(float((np.maximum(u, 0) * p0).sum() * 100), 1), "shorts", round(float((np.maximum(-u, 0) * p0).sum() * 100), 1),
                          "| longs to the close", round(float((np.maximum(u, 0) * (M[i] - p0)).sum() * 100), 1), "to each low", round(float((np.maximum(u, 0) * (np.nan_to_num(lo[i]) - p0)).sum() * 100), 1),
                          "| shorts to the close", round(float((np.minimum(u, 0) * (M[i] - p0)).sum() * 100), 1))
        # lost stakes: how far above twice the entry the coin went after the closing
        d = b.deals[b.deals.why == "lost"]
        d = d[(t[d.exit] > pd.Timestamp(a))]
        rows = []
        for (coin, k), q in d.groupby(["coin", "exit"]):
            e, last = np.average(q.entry_price, weights=np.abs(q.units)), min(int(q.entry.max()) + 168, len(t) - 1)
            hh = float(np.nanmax(m.high[k:last + 1, coin])) / e
            rows.append((t[k].date(), np.sign(q.units.sum()), round(float(m.high[k, coin]) / e, 2), round(float(m.mark[k, coin]) / e, 2), round(hh, 2), round(float(np.abs(q.units).sum() * e / b.equity[day[k]]) * 100, 2)))
        x = pd.DataFrame(rows, columns=["day", "side", "high of the hour / entry", "close / entry", "highest till planned end / entry", "stake, % of the book"])
        print("lost stakes", len(x), "\n", x.to_string())
    D = pd.concat(keep)
    D.to_parquet(SCR / "hours.parquet")


if __name__ == "__main__":
    main()
