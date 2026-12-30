"""Checker's own recomputation of crypto-r07, written from the plan of the look alone.

The stored day-ahead ranking (trees, 24 h, monthly fits) on the 35 most traded Binance perpetuals
of each day, best fifth long, worst fifth short, 01:00 UTC to 01:00 UTC, 2022 to 30 December 2024.
Reads development tables only (they end on 31 December 2024). Writes to the folder given by --out.

Readings where the plan is silent:
- volume: median of the 30 calendar days before t, days without a trade count as zero;
- coins without volatility or beta are left out before the 35 are taken;
- market for beta: equal mean of all spot coins with a return that day;
- daily close: last traded hour of the UTC day;
- price: first hourly open from 01:00 (searched 24 h), else the last close before;
- funding: sum of the rates paid while held, on the entry stake;
- turnover: change of target weights by contract (drift of prices ignored).

Found in the comparison, left as run: the "old close" entry departs from the plan (entry should be
the first price after 01:00). It moves one day, 1 April 2022, where the archive lacks two days
(+0.07 bp on the whole if set right).
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm, rankdata

STORE = Path(os.environ["QUANTDESK_STORE"])
BASE = STORE / "nl_results" / "crypto_base" / "dev"
FORECASTS = STORE / "nl_results" / "crypto_models" / "run" / "forecasts.npz"
TABLES = STORE / "nl_results" / "center" / "ml_coin_rank_ls" / "tables.npz"
UM0 = pd.Timestamp("2020-01-01")
SPOT0 = pd.Timestamp("2017-08-01")
FIRST, LAST = pd.Timestamp("2022-01-01"), pd.Timestamp("2024-12-30")
DAY = pd.Timedelta(days=1)
COST = 2.5  # bp a trade
STRENGTH = 25.78 / 37.70


class Data:
    def __init__(self) -> None:
        coins = pd.read_csv(BASE / "coins.csv")
        self.spot = coins[coins.market == "spot"].reset_index(drop=True)
        self.um = coins[coins.market == "um"].reset_index(drop=True)
        load = lambda name: np.load(BASE / f"{name}.npy")  # noqa: E731
        self.open, self.close = load("um_60/open"), load("um_60/close")
        self.funding = load("um_60/funding").astype(float)
        quote, trades = load("um_60/quote"), load("um_60/trades")
        n, hours = self.open.shape
        if UM0 + pd.Timedelta(hours=hours) != pd.Timestamp("2025-01-01"):
            raise SystemExit("unexpected end of the perpetual tables")
        self.dq = quote.reshape(n, -1, 24).sum(axis=2, dtype=float)
        self.dt = trades.reshape(n, -1, 24).sum(axis=2, dtype=float)

        close = load("spot_60/close")
        if SPOT0 + pd.Timedelta(hours=close.shape[1]) != pd.Timestamp("2025-01-01"):
            raise SystemExit("unexpected end of the spot table")
        cube = close.reshape(len(close), -1, 24).astype(float)
        daily = np.full(cube.shape[:2], np.nan)
        for h in range(24):
            daily = np.where(np.isfinite(cube[:, :, h]), cube[:, :, h], daily)
        self.ret = np.full_like(daily, np.nan)
        self.ret[:, 1:] = np.log(daily[:, 1:] / daily[:, :-1])
        count = np.isfinite(self.ret).sum(axis=0)
        self.market = np.nansum(self.ret, axis=0) / np.where(count > 0, count, np.nan)

        z = np.load(FORECASTS)
        times = pd.DatetimeIndex(z["times"])
        names = z["names"]
        row = {c: k for k, c in enumerate(self.spot.coin)}
        name_row = np.array([row[x] for x in names])
        value = z["monthly M1"][:, 1].astype(float)
        m, i = z["m"], z["i"]
        self.forecast: dict[pd.Timestamp, tuple[np.ndarray, np.ndarray]] = {}
        midnight = np.flatnonzero(times.hour == 0)
        order = np.argsort(m, kind="stable")
        starts = np.searchsorted(m[order], midnight)
        ends = np.searchsorted(m[order], midnight, side="right")
        for k, a, b in zip(midnight, starts, ends, strict=True):
            rows = order[a:b]
            ok = np.isfinite(value[rows])
            self.forecast[times[k]] = (name_row[i[rows][ok]], value[rows][ok])
        self.by_asset: dict[str, list[int]] = {}
        for k, a in enumerate(self.um.asset):
            self.by_asset.setdefault(a, []).append(k)

    def vol_beta(self, t: pd.Timestamp) -> tuple[np.ndarray, np.ndarray]:
        """Known at 00:00 of t: returns of the days t-1 and before."""
        k = (t - SPOT0).days
        window = self.ret[:, k - 30:k]
        n = np.isfinite(window).sum(axis=1)
        vol = np.full(len(window), np.nan)
        ok = n >= 20
        vol[ok] = np.nanstd(window[ok], axis=1, ddof=1)
        y = self.ret[:, k - 60:k]
        x = np.where(np.isfinite(y), self.market[k - 60:k], np.nan)
        n = np.isfinite(x).sum(axis=1)
        beta = np.full(len(y), np.nan)
        ok = n >= 30
        dx = x[ok] - np.nanmean(x[ok], axis=1, keepdims=True)
        dy = y[ok] - np.nanmean(y[ok], axis=1, keepdims=True)
        slope = np.nansum(dx * dy, axis=1) / np.nansum(dx * dx, axis=1)
        beta[ok] = np.clip(0.75 * slope + 0.25, 0.0, 3.0)
        return vol, beta

    def price(self, c: int, t: pd.Timestamp) -> tuple[float, bool]:
        """First open from 01:00 of t; the flag says none followed and an old close is used."""
        j = (t - UM0).days * 24 + 1
        later = self.open[c, j:j + 24]
        hit = np.flatnonzero(np.isfinite(later))
        if len(hit):
            return float(later[hit[0]]), False
        before = self.close[c, :j]
        return float(before[np.isfinite(before)][-1]), True


def scaled(x: np.ndarray) -> np.ndarray:
    return 2.0 * (rankdata(x) - 1.0) / (len(x) - 1) - 1.0


def freed(forecast: np.ndarray, vol: np.ndarray, beta: np.ndarray) -> np.ndarray:
    rv, rb = scaled(vol), scaled(beta)
    x = np.column_stack([np.ones(len(rv)), rv, rv**2, rb])
    y = scaled(forecast)
    return y - x @ np.linalg.lstsq(x, y, rcond=None)[0]


def run(data: Data, size: int | None = 35, shift: int = 0, seed: int | None = None,
        tables: dict | None = None) -> tuple[pd.DataFrame, list, dict]:
    """One book. ``shift`` = 1 takes the forecast of the day after (a deliberate look-ahead);
    ``seed`` replaces the forecast by noise; ``tables`` replaces own inputs by stored ones."""
    rng = np.random.default_rng(seed) if seed is not None else None
    rows, picks, previous = [], [], {}
    info = {"short_days": 0, "no_vol_beta_in_top": 0, "stale_exit": 0, "stale_entry": 0,
            "newer_listing_in_top": 0}
    for t in pd.date_range(FIRST, LAST):
        k = (t - UM0).days
        spot_rows, value = data.forecast[t + shift * DAY]
        if rng is not None:
            value = rng.random(len(value))
        if tables is None:
            vol, beta = data.vol_beta(t)
        else:
            d = tables["day"][t]
            vol, beta = tables["vol"][d], tables["beta"][d]
        cand = []
        for s, f in zip(spot_rows, value, strict=True):
            perps = [c for c in data.by_asset.get(data.spot.asset[s], []) if data.dt[c, k - 1] > 0]
            if tables is not None:
                if not tables["have"][d, s]:
                    continue
                c = int(tables["pick"][d, s])
                volume = float(tables["volu"][d, s])
            else:
                if not perps:
                    continue
                c = max(perps, key=lambda p: data.dq[p, k - 1])
                volume = float(np.median(data.dq[c, k - 30:k]))
            complete = np.isfinite(vol[s]) and np.isfinite(beta[s])
            cand.append((volume, c, s, f, vol[s], beta[s], complete))
        cand.sort(key=lambda r: -r[0])
        if size is not None:
            info["no_vol_beta_in_top"] += sum(not r[6] for r in cand[:size])
        cand = [r for r in cand if r[6]][:size]
        info["short_days"] += size is not None and len(cand) < size
        if size is not None:
            info["newer_listing_in_top"] += sum(data.dt[r[1], k - 30] == 0 for r in cand)
        _, um_rows, spot_ids, f, v, b, _ = map(np.array, zip(*cand, strict=True))
        score = scaled(freed(f, v, b))
        sides = {+1: np.flatnonzero(score > 0.6 + 1e-9), -1: np.flatnonzero(score < -0.6 - 1e-9)}
        out, weights = {"date": t, "coins": len(cand)}, {}
        for side, idx in sides.items():
            price, fund = [], []
            for n in idx:
                c = int(um_rows[n])
                p0, old0 = data.price(c, t)
                p1, old1 = data.price(c, t + DAY)
                info["stale_entry"] += old0
                info["stale_exit"] += old1
                j = k * 24 + 1
                price.append(p1 / p0 - 1.0)
                fund.append(-data.funding[c, j:j + 24].sum())
                weights[c] = weights.get(c, 0.0) + side / len(idx)
                picks.append((t, side, data.um.symbol[c], price[-1], fund[-1]))
            name = "long" if side > 0 else "short"
            out[f"{name}_n"] = len(idx)
            out[f"{name}_price"] = np.mean(price) * 1e4
            out[f"{name}_fund"] = np.mean(fund) * 1e4
        out["traded"] = sum(abs(weights.get(c, 0.0) - previous.get(c, 0.0))
                            for c in set(weights) | set(previous))
        previous = weights
        rows.append(out)
    d = pd.DataFrame(rows).set_index("date")
    d["price"] = d.long_price - d.short_price
    d["funding"] = d.long_fund - d.short_fund
    d["spread"] = d.price + d.funding
    return d, picks, info


def mean_se(x: pd.Series) -> list[float]:
    return [float(x.mean()), float(x.std(ddof=1) / np.sqrt(len(x)))]


def summary(d: pd.DataFrame) -> dict:
    spans = {"all": d, "2022": d.loc["2022"], "2023": d.loc["2023"], "2024": d.loc["2024"],
             "2023+2024": d.loc["2023":"2024"]}
    out = {name: {"days": len(x), **{c: mean_se(x[c]) for c in ("spread", "price", "funding")},
                  "traded": float(x.traded.mean()),
                  "long": float((x.long_price + x.long_fund).mean()),
                  "short": float((x.short_price + x.short_fund).mean())}
           for name, x in spans.items()}
    mean, traded = d.spread.mean(), d.traded.mean()
    judged = mean * STRENGTH
    sd = d.spread.std(ddof=1)
    net = judged - COST * traded
    pnl = (d.spread - COST * d.traded) / 2.0
    path = np.concatenate([[0.0], pnl.cumsum().to_numpy()])
    fall = np.maximum.accumulate(path) - path
    out["derived"] = {
        "traded": float(traded), "cost_bp": float(COST * traded),
        "need_twice": float(2 * COST * traded),
        "swing_year_pct": float(sd / 2 * np.sqrt(365) / 100), "judged": float(judged),
        "edge_over_cost_judged": float(judged / (COST * traded)),
        "edge_over_cost_3y": float(mean / (COST * traded)),
        "edge_over_cost_2023_24": float(d.loc["2023":"2024"].spread.mean()
                                        / (COST * d.loc["2023":"2024"].traded.mean())),
        "power_699": float(norm.cdf(net * np.sqrt(699) / sd - 1.645)),
        "largest_loss_pct": float(fall.max() / 100),
        "largest_loss_from": str(d.index[max(int(np.argmax(path[:np.argmax(fall) + 1])) - 1,
                                         0)].date()),
        "largest_loss_to": str(d.index[max(int(np.argmax(fall)) - 1, 0)].date()),
        "net_year_pct_judged": float(net / 2 * 365 / 100),
        "net_sharpe_3y": float(pnl.mean() / pnl.std(ddof=1) * np.sqrt(365)),
        "gross_sharpe_3y": float(mean / sd * np.sqrt(365)),
        "orders": None}
    return out


def stored_tables(data: Data) -> dict:
    """The second run: volatility, beta, pick, volume and have of an earlier round, on own rows."""
    z = np.load(TABLES, allow_pickle=True)
    row = {c: k for k, c in enumerate(data.spot.coin)}
    cols = [row[x] for x in z["names"]]
    out: dict = {"day": {t: n for n, t in enumerate(pd.DatetimeIndex(z["days"]))}}
    for name in ("vol", "beta", "volu", "pick", "have"):
        a = z[name]
        fill = np.nan if a.dtype.kind == "f" else 0
        full = np.full((len(a), len(data.spot)), fill, dtype=a.dtype)
        full[:, cols] = a
        out[name] = full
    out["volu"] = np.where(np.isfinite(out["volu"]), out["volu"], -1.0)
    return out


def input_gaps(data: Data, tables: dict) -> dict:
    """How far own inputs and the stored ones differ, over every coin-day with a forecast."""
    got: dict = {k: [] for k in ("vol", "beta", "volu", "vol_1", "beta_1")}
    n = only_own = only_stored = pick_differs = both = 0
    for t in pd.date_range(FIRST, LAST):
        k, d = (t - UM0).days, tables["day"][t]
        vol, beta = data.vol_beta(t)
        for s in data.forecast[t][0]:
            perps = [c for c in data.by_asset.get(data.spot.asset[s], []) if data.dt[c, k - 1] > 0]
            have = bool(tables["have"][d, s])
            n += 1
            only_own += bool(perps) and not have
            only_stored += have and not perps
            if not (perps and have):
                continue
            both += 1
            c = max(perps, key=lambda p: data.dq[p, k - 1])
            pick_differs += c != int(tables["pick"][d, s])
            got["volu"].append((float(np.median(data.dq[c, k - 30:k])), tables["volu"][d, s]))
            got["vol"].append((vol[s], tables["vol"][d, s]))
            got["beta"].append((beta[s], tables["beta"][d, s]))
    out = {"coin_days": n, "both": both, "only_own_perpetual": only_own,
           "only_stored_have": only_stored, "pick_differs": int(pick_differs)}
    for name, pairs in got.items():
        if not pairs:
            continue
        a, b = np.array(pairs, dtype=float).T
        ok = np.isfinite(a) & np.isfinite(b)
        out[name] = {"n": int(ok.sum()), "corr": float(np.corrcoef(a[ok], b[ok])[0, 1]),
                     "median_abs_gap": float(np.median(np.abs(a[ok] - b[ok]))),
                     "nan_only_own": int((~np.isfinite(a) & np.isfinite(b)).sum()),
                     "nan_only_stored": int((np.isfinite(a) & ~np.isfinite(b)).sum())}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--checks", action="store_true")
    ap.add_argument("--tables", action="store_true", help="second run with the stored inputs")
    args = ap.parse_args()
    out = Path(args.out)
    data = Data()
    if args.tables:
        stored = stored_tables(data)
        print("input gaps:", json.dumps(input_gaps(data, stored), indent=1, default=float))
        d, picks, info = run(data, tables=stored)
        s = summary(d)
        d.to_csv(out / "mine_stored_daily.csv")
        pd.DataFrame(picks, columns=["date", "side", "symbol", "price", "funding"]).to_csv(
            out / "mine_stored_picks.csv", index=False)
        (out / "mine_stored.json").write_text(json.dumps(s, indent=1, default=float))
        shown = {"all": s["all"], "2024": s["2024"], "derived": s["derived"], "info": info}
        print(json.dumps(shown, default=float))
        return
    d, picks, info = run(data)
    s = summary(d)
    s["derived"]["orders"] = int(len(picks))
    s["info"] = info
    d.to_csv(out / "mine_daily.csv")
    pd.DataFrame(picks, columns=["date", "side", "symbol", "price", "funding"]).to_csv(
        out / "mine_picks.csv", index=False)
    (out / "mine.json").write_text(json.dumps(s, indent=1, default=float))
    print(json.dumps(s, indent=1, default=float))
    if not args.checks:
        return
    a, _, _ = run(data, size=None)
    print("check of the program, all coins with a perpetual:", "spread", mean_se(a.spread),
          "price", mean_se(a.price), "funding", mean_se(a.funding), "traded", a.traded.mean(),
          "coins", a.coins.mean())
    a, _, _ = run(data, shift=1)
    print("check, forecast of the day after (wrong on purpose):", mean_se(a.spread))
    got = []
    for seed in range(20):
        a, _, _ = run(data, seed=seed)
        swing = a.spread.std(ddof=1) / 2 * np.sqrt(365) / 100
        got.append([a.spread.mean(), a.traded.mean(), swing])
    got = np.array(got)
    print("check, random ranking, 20 draws: mean", got[:, 0].mean(), "spread of draws",
          got[:, 0].std(ddof=1), "min max", got[:, 0].min(), got[:, 0].max(),
          "traded", got[:, 1].mean(), "swing % a year", got[:, 2].mean())


if __name__ == "__main__":
    main()
