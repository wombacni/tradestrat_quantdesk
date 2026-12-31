"""Checker's own recomputation of round events_flow-r09, written from the page alone.

No return after a midnight is computed. 2025 and 2026 are never opened.
Run: OMP_NUM_THREADS=3 python check_r09.py <scratch folder>
"""

import json
import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

warnings.filterwarnings("ignore", category=RuntimeWarning)

STORE = Path(os.environ["QUANTDESK_STORE"])
DEV = STORE / "nl_results/crypto_base/dev"
HERE = Path(__file__).resolve().parents[1]
MONTHS = [str(p) for p in pd.period_range("2023-08", "2024-12", freq="M")]
ZERO = pd.Timestamp("2020-01-01")
NDAY = 1827                                     # midnight d ends day d: ZERO + d + 1 days
SPLIT = (pd.Timestamp("2024-08-01") - ZERO).days - 1


# ------------------------------------------------------------------ Binance, one row a symbol
def lay_over(a, groups):
    """Lives of one contract on one row: the first finite value wins."""
    out = np.full((len(groups), a.shape[1]), np.nan, dtype=np.float64)
    for i, rows in enumerate(groups):
        for r in rows:
            out[i] = np.where(np.isnan(out[i]), a[r], out[i])
    return out


def binance():
    coins = pd.read_csv(DEV / "coins.csv")
    um = coins[coins.market == "um"].reset_index(drop=True)
    symbols = sorted(um.symbol.unique())
    g60 = [np.flatnonzero(um.symbol.values == s) for s in symbols]
    names = json.loads((DEV / "um_5/done.json").read_text())["names"]
    row = {n: i for i, n in enumerate(names)}
    g5 = [[row[c] for c in um.coin[r] if c in row] for r in g60]
    hour = {f: lay_over(np.load(DEV / f"um_60/{f}.npy"), g60)
            for f in ("close", "high", "low", "quote", "buy", "funding")}
    end = {f: lay_over(np.load(DEV / f"um_5/{f}.npy", mmap_mode="r")[:, 287::288], g5)
           for f in ("oi", "ls_all", "ls_top")}
    return symbols, hour, end


def daily_tables(hour):
    n = hour["close"].shape[0]

    def shape(f):
        return hour[f].reshape(n, NDAY, 24)

    close = pd.DataFrame(shape("close").reshape(-1, 24).T).ffill().iloc[-1]
    close = close.to_numpy().reshape(n, NDAY)
    quote = np.nansum(shape("quote"), axis=2)
    base = np.nansum(shape("quote") / shape("close"), axis=2)
    return {"close": close, "high": np.nanmax(shape("high"), axis=2),
            "low": np.nanmin(shape("low"), axis=2), "quote": quote, "base": base,
            "buy": np.nansum(shape("buy"), axis=2),
            "funding": np.nansum(shape("funding"), axis=2),
            "vwap": np.where(base > 0, quote / base, np.nan)}


# ------------------------------------------------------------------ positions and the target
def positions(symbols, hour):
    """One row per open buying position, midnight and coin."""
    d = pd.concat([pd.read_parquet(STORE / f"ext/ma_gmx_accounts/changes_{m}.parquet")
                   for m in MONTHS], ignore_index=True)
    d = d[d.isLong].copy()
    d["market"] = d.market.str.lower()
    m = pd.read_csv(HERE / "masters/follow/markets.csv")
    contract = dict(zip(m.market.str.lower(), m.contract, strict=True))
    number = {s: i for i, s in enumerate(symbols)}
    d["coin"] = d.market.map(contract).map(number)
    d = d[d.coin.notna()].copy()
    d["coin"] = d.coin.astype(int)
    d = d.sort_values(["account", "market", "block"], kind="stable").reset_index(drop=True)
    # one power of ten a market
    h = ((d.timestamp.to_numpy() - int(ZERO.timestamp())) // 3600).clip(0, NDAY * 24 - 1)
    ref = hour["close"][d.coin.to_numpy(), h]
    ratio = pd.Series(np.log10(d.executionPrice.to_numpy() / ref), index=d.index)
    power = ratio.groupby(d.market).median().round()
    d["price"] = d.executionPrice / 10.0 ** d.market.map(power)
    off = ratio - d.market.map(power)
    entry = np.full(len(d), np.nan)
    key = None
    avg = np.nan
    taken_over = unknown = 0
    for i, (a, mk, kind, after, delta, price) in enumerate(zip(
            d.account.to_numpy(), d.market.to_numpy(), d["type"].to_numpy(),
            d.sizeInUsd.to_numpy(), d.sizeDeltaUsd.to_numpy(), d.price.to_numpy(),
            strict=True)):
        if (a, mk) != key:
            key, avg = (a, mk), np.nan
        if after <= 1:
            avg = np.nan
        elif kind == "increase":
            before = after - delta
            if before <= 1:
                avg = price
            elif np.isnan(avg):
                avg = price                     # earlier part unknown: this price for all
                taken_over += 1
            else:
                avg = after / (before / avg + delta / price)
        elif np.isnan(avg):
            unknown += 1                        # entry unknown until closed: not counted
        entry[i] = avg
    d["entry"] = entry
    info = {"taken_over": taken_over, "unknown": unknown,
            "price_off_over_5pct": float((off.abs() > np.log10(1.05)).mean())}
    zero = int(ZERO.timestamp())
    day = -((zero - d.timestamp.to_numpy()) // 86400)          # days from ZERO, rounded up
    nxt = pd.Series(day).groupby([d.account, d.market]).shift(-1).fillna(NDAY + 1)
    first, stop = day, nxt.to_numpy().astype(int)
    keep = (d.sizeInUsd.to_numpy() > 10) & ~np.isnan(entry) & (stop > first)
    reps = (stop - first)[keep]
    idx = np.repeat(np.flatnonzero(keep), reps)
    step = np.arange(reps.sum()) - np.repeat(np.cumsum(reps) - reps, reps)
    out = pd.DataFrame({"day": first[idx] + step - 1, "coin": d.coin.to_numpy()[idx],
                        "half": d.account.to_numpy()[idx] % 2,
                        "entry": d.entry.to_numpy()[idx]})
    return out[(out.day >= 0) & (out.day < NDAY)], info


def shares(pos, close):
    price = close[pos.coin.to_numpy(), pos.day.to_numpy()]
    pos = pos.assign(under=(pos.entry > price).astype(float))[np.isfinite(price)]
    g = pos.groupby(["day", "coin"]).under.agg(["size", "sum"])
    h = pos.groupby(["day", "coin", "half"]).under.agg(["size", "sum"]).unstack("half")
    g = g.rename(columns={"size": "n", "sum": "k"})
    for x in (0, 1):
        g[f"n{x}"] = h[("size", x)]
        g[f"k{x}"] = h[("sum", x)]
    g = g.fillna(0).reset_index()
    g["share"] = g.k / g.n
    return g


def judged_rows(g):
    j = g[(g.n >= 40) & (g.n0 >= 15) & (g.n1 >= 15)]
    return j[j.groupby("day").coin.transform("size") >= 8].copy()


# ------------------------------------------------------------------ scoring
def rest(values, returns):
    """Rank of the values less a straight line on the ranks of the three returns (one day)."""
    y = pd.Series(values).rank().to_numpy()
    x = np.column_stack([np.ones(len(y))] + [pd.Series(c).rank().to_numpy() for c in returns.T])
    return y - x @ np.linalg.lstsq(x, y, rcond=None)[0]


RET = ["r1", "r7", "r28"]


def day_scores(frame, a, b=None, plain=False):
    """Correlation by day of the rest of a with column b (or with the rest of b given as rest)."""
    out = {}
    for day, t in frame.groupby("day"):
        r = t[RET].to_numpy()
        u = rest(t[a].to_numpy(), r) if not plain else t[a].rank().to_numpy()
        v = rest(t[b].to_numpy(), r) if not plain else t[b].rank().to_numpy()
        if np.std(u) > 1e-9 and np.std(v) > 1e-9:
            out[day] = np.corrcoef(u, v)[0, 1]
    return pd.Series(out)


def periods(frame):
    return {"fit months": frame[frame.day <= SPLIT], "last months": frame[frame.day > SPLIT]}


# ------------------------------------------------------------------ inputs
def lag(a, k):
    out = np.full_like(a, np.nan)
    out[:, k:] = a[:, :-k]
    return out


def roll(a, k, how, least=None):
    f = pd.DataFrame(a.T).rolling(k, min_periods=least or max(1, k // 2))
    return getattr(f, how)().to_numpy().T


def ledger(oi, vwap, close):
    """5% of the contracts renewed a day, growth enters at the day's mean price."""
    n = oi.shape[0]
    out = np.full_like(oi, np.nan)
    amount = np.zeros_like(oi)                  # contracts by day of entry
    last = np.full(n, np.nan)
    for t in range(oi.shape[1]):
        ok = np.isfinite(oi[:, t]) & (oi[:, t] > 0) & np.isfinite(vwap[:, t])
        new = ok & np.isnan(last)
        amount[new, t] = oi[new, t]
        old = ok & ~new
        amount[old] *= 0.95
        amount[old, t] += 0.05 * last[old]
        grow = old & (oi[:, t] > np.where(np.isnan(last), np.inf, last))
        amount[grow, t] += oi[grow, t] - last[grow]
        fall = old & ~grow
        amount[fall] *= (oi[fall, t] / last[fall])[:, None]
        last[ok] = oi[ok, t]
        total = amount[:, :t + 1].sum(axis=1)
        above = (amount[:, :t + 1] * (vwap[:, :t + 1] > close[:, t:t + 1])).sum(axis=1)
        out[:, t] = np.where(ok & (total > 0), above / total, np.nan)
    return out


def crude(hour, close, days):
    """Share of past volume (in coins) traded above today's price, by half-life in days."""
    typical = (hour["high"] + hour["low"] + hour["close"]) / 3
    volume = np.nan_to_num(hour["quote"] / hour["close"])
    out = {h: np.full_like(close, np.nan) for h in (2, 5, 20, 60)}
    for h, table in out.items():
        for t in days:
            a, b = max(0, (t + 1 - 10 * h) * 24), (t + 1) * 24
            w = volume[:, a:b] * (0.5 ** ((b - 1 - np.arange(a, b)) / (24 * h)))
            above = (w * (typical[:, a:b] > close[:, t:t + 1])).sum(axis=1)
            table[:, t] = above / w.sum(axis=1)
    return out


def inputs(hour, day, end, days):
    c, q = day["close"], day["quote"]
    one = c / lag(c, 1) - 1
    f = {f"r{k}": c / lag(c, k) - 1 for k in (1, 2, 3, 7, 14, 28, 60, 90, 180)}
    for k in (7, 28, 90, 180):
        f[f"high{k}"] = c / roll(day["high"], k, "max") - 1
    for k in (28, 90):
        f[f"low{k}"] = c / roll(day["low"], k, "min") - 1
        up = np.where(np.isfinite(one), (one > 0).astype(float), np.nan)
        f[f"up{k}"] = roll(up, k, "mean")
    for k in (7, 28, 90):
        f[f"paid{k}"] = c / (roll(q, k, "sum") / roll(day["base"], k, "sum")) - 1
    for h, v in crude(hour, c, days).items():
        f[f"crude{h}"] = v
    logret = np.log(c / lag(c, 1))
    f["sw7"], f["sw28"] = roll(logret, 7, "std"), roll(logret, 28, "std")
    f["swratio"] = f["sw7"] / f["sw28"]
    f["best28"], f["worst28"] = roll(one, 28, "max"), roll(one, 28, "min")
    f["vol1"] = q / roll(q, 28, "mean")
    f["vol7"] = roll(q, 7, "mean") / roll(q, 90, "mean")
    for k in (1, 7, 28):
        f[f"buy{k}"] = roll(day["buy"], k, "sum", 1) / roll(q, k, "sum", 1)
        f[f"oi{k}"] = end["oi"] / lag(end["oi"], k) - 1
        f[f"fund{k}"] = roll(day["funding"], k, "sum")
    f["oivol"] = end["oi"] * c / roll(q, 7, "mean")
    f["ledger"] = ledger(end["oi"], day["vwap"], c)
    for name, col in (("all", "ls_all"), ("top", "ls_top")):
        level = np.log(end[col])
        f[f"ls_{name}"] = level
        f[f"ls_{name}7"] = level - lag(level, 7)
    f["ls_all28"] = np.log(end["ls_all"]) - lag(np.log(end["ls_all"]), 28)
    assert len(f) == 47, len(f)
    return f


def ranked(f, close, days):
    alive = np.isfinite(close) & np.isfinite(lag(close, 28))
    cube = np.zeros((len(days), close.shape[0], len(f)))
    for j, v in enumerate(f.values()):
        v = np.where(alive & np.isfinite(v), v, np.nan)[:, days]
        t = pd.DataFrame(v)
        cube[:, :, j] = ((t.rank() - 0.5) / t.count() - 0.5).fillna(0).to_numpy().T
    return cube


# ------------------------------------------------------------------ the fit
def fit_guess(teach, judged, names):
    """One coin left out; no midnight after 1 August 2024 in any fit."""
    cols = [names.index(x) for x in RET]
    xt = np.stack(teach.x.to_list())
    xj = np.stack(judged.x.to_list())
    guess = np.full(len(judged), np.nan)
    for coin in sorted(judged.coin.unique()):
        use = ((teach.coin != coin) & (teach.day <= SPLIT)).to_numpy()
        t = teach[use]
        enough = (t.groupby("day").coin.transform("size") >= 4).to_numpy()
        t, x = t[enough], xt[use][enough]
        assert t.day.max() <= SPLIT and coin not in set(t.coin)
        y = (t.share - t.groupby("day").share.transform("mean")).to_numpy()
        w = (t.n / (t.n + 30)).to_numpy()
        line = np.column_stack([np.ones(len(t)), x[:, cols]])
        beta = np.linalg.lstsq(line * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None)[0]
        y = y - line @ beta
        mine = (judged.coin == coin).to_numpy()
        out = 0.0
        for seed in range(5):
            m = HistGradientBoostingRegressor(
                learning_rate=0.05, max_iter=200, max_leaf_nodes=8, min_samples_leaf=100,
                l2_regularization=10, max_features=0.3, early_stopping=False, random_state=seed)
            out = out + m.fit(x, y, sample_weight=w).predict(xj[mine]) / 5
        guess[mine] = out
    return guess, len(t)


def main(scratch):
    symbols, hour, end = binance()
    day = daily_tables(hour)
    pos, info = positions(symbols, hour)
    g = shares(pos, day["close"])
    j = judged_rows(g)
    print("positions", info)
    print("judged coin-days, days, coins", len(j), j.day.nunique(), j.coin.nunique())
    days = sorted(g[g.n >= 20].day.unique())
    f = inputs(hour, day, end, days)
    names = list(f)
    cube = ranked(f, day["close"], days)
    where = {d: i for i, d in enumerate(days)}
    for k in RET:
        g[k] = f[k][g.coin.to_numpy(), g.day.to_numpy()]
    g["x"] = [cube[where[d], c] if d in where else None for d, c in
              zip(g.day, g.coin, strict=True)]
    j = judged_rows(g)
    assert np.isfinite(j[RET].to_numpy()).all()

    for half in (0, 1):
        j[f"s{half}"] = j[f"k{half}"] / j[f"n{half}"]
    print("halves plain (ranks)", day_scores(j, "s0", "s1", plain=True).mean())
    print("halves plain (shares)",
          j.groupby("day")[["s0", "s1"]].apply(lambda t: t.s0.corr(t.s1)).mean())
    print("halves rest", day_scores(j, "s0", "s1").mean())

    teach = g[g.n >= 20].copy()
    j["guess"], rows = fit_guess(teach, j, names)
    print("teaching rows of the last fold", rows)
    for h in (2, 5, 20, 60):
        j[f"crude{h}"] = f[f"crude{h}"][j.coin.to_numpy(), j.day.to_numpy()]
    for label, t in periods(j).items():
        print(label, "coin-days", len(t), "days", t.day.nunique(), "coins", t.coin.nunique())
        for col in ("guess", "crude2", "crude5", "crude20", "crude60"):
            print(f"  {col:8s} {day_scores(t, col, 'share').mean():.3f}")
        t = t.copy()
        t["odds"] = np.log((t.k + 0.5) / (t.n - t.k + 0.5))
        for col in ("odds", "guess"):
            t[col + "_in"] = t[col] - t.groupby("coin")[col].transform("mean")
        print(f"  state    {day_scores(t, 'guess_in', 'odds_in').mean():.3f}")
    j.drop(columns="x").assign(symbol=[symbols[c] for c in j.coin]).to_csv(
        scratch / "judged.csv", index=False)
    np.save(scratch / "cube.npy", cube)
    (scratch / "names.json").write_text(json.dumps({"names": names, "days": [int(d) for d in days],
                                                    "symbols": symbols}))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
