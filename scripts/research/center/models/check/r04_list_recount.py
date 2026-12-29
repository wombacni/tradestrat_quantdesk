"""Checker's recount of the list of ml_coin_week_rank_unranked, from the plan's text, at 00:00 UTC.

Names, days, dollars, trades and whether an input exists. No return is computed. Closes are read
from the development tables alone (to 2024), for the flag against made volume and nothing else; of
2025 and 2026 no open, high, low or close file is opened, and ``holes.csv`` is read without its
price ratio.

    python r04_list_recount.py <folder for the output>
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"]) / "nl_results"
DEV = STORE / "crypto_base" / "dev"
READ = STORE / "center" / "ml_coin_week_rank_v2" / "read"
NEW = READ / "tables"
ZERO = pd.Timestamp("2020-01-01")                    # hour row 0 is the bar that ends at 01:00
HOUR, DAY, WEEK = pd.Timedelta(hours=1), pd.Timedelta(days=1), pd.Timedelta(days=7)
DEV_HOURS = 43848
FIRST, LAST = pd.Timestamp("2022-01-01"), pd.Timestamp("2026-11-30")


# ------------------------------------------------------------------------------------- tables
def coins():
    d = pd.read_csv(DEV / "coins.csv", dtype=str, keep_default_na=False)
    out = {}
    for m, f in (("um", "um_coins.csv"), ("spot", "spot_coins.csv")):
        old = d[d["market"] == m].reset_index(drop=True)
        new = pd.read_csv(NEW / f, dtype=str, keep_default_na=False)
        if list(old["coin"]) != list(new["coin"][:len(old)]):
            raise SystemExit(f"{m}: the stored coins are not the first rows of the read's")
        out[m] = (new, len(old))
    return out


def hourly(market: str, name: str, n: int, old: int) -> np.ndarray:
    new = np.load(NEW / f"{market}_{name}.npy", mmap_mode="r")
    out = np.zeros((n, DEV_HOURS + new.shape[1]), dtype=np.float32)
    if name == "hs":
        out[:] = np.nan
    a = np.load(DEV / f"{market}_60" / f"{name}.npy", mmap_mode="r")
    out[:old, :DEV_HOURS] = a[:, -DEV_HOURS:]
    out[:, DEV_HOURS:] = new
    return out if name == "hs" else np.nan_to_num(out, copy=False)


def fill_holes(trades, hs, spot_trades, um_coins, spot_coins):
    """The two spans of 2022: contracts silent through the whole span that traded in the hour
    before, their coin trading on spot in every hour. They count as traded; last half-spread."""
    trades, hs = trades.copy(), hs.copy()
    n = 0
    for start, hours in (("2022-02-26 01:00", 72), ("2022-04-01 01:00", 48)):
        a = int((pd.Timestamp(start) - ZERO) / HOUR) - 1
        silent = (trades[:, a - 1] > 0) & ~(trades[:, a:a + hours] > 0).any(axis=1)
        whole = (spot_trades[:, a - 1:a + hours] > 0).all(axis=1)
        has = set(spot_coins["asset"][whole])
        k = np.flatnonzero(silent & um_coins["asset"].isin(has).to_numpy())
        trades[k, a:a + hours] = 1
        hs[k, a:a + hours] = hs[k, a - 1][:, None]
        n += len(k)
        print(f"hole {start}: {len(k)} contracts")
    return trades, hs


# ------------------------------------------------------------------------------------- by day
def daily(quote, trades):
    """days x coins: dollars, number of trades, a trade on the day."""
    n, h = quote.shape
    d = h // 24
    q = quote[:, :d * 24].astype(float).reshape(n, d, 24).sum(axis=2).T
    t = trades[:, :d * 24].astype(float).reshape(n, d, 24).sum(axis=2).T
    return q, t, t > 0


def rolled(x, n, how, least=None):
    r = pd.DataFrame(x).rolling(n, min_periods=n if least is None else least)
    return getattr(r, how)().to_numpy()


def size_parts(quote, trades):
    q, t, on = daily(quote, trades)
    d = len(q)
    silent = np.cumsum((trades[:, :d * 24] <= 0).astype(np.int32), axis=1)
    ends = np.arange(d) * 24 + 23
    before = np.where(ends - 720 >= 0, silent[:, np.maximum(ends - 720, 0)], 0)
    silent_720 = (silent[:, ends] - before).T
    silent_720 = np.where((ends >= 719)[:, None], silent_720, 10**6)
    last_hour = trades[:, ends].T > 0
    with np.errstate(invalid="ignore"):
        pre = ((rolled(on.astype(float), 30, "sum") == 30) & (rolled(q, 30, "median") >= 5e6)
               & (silent_720 <= 0.02 * 720) & (rolled(t, 30, "median") >= 5000))
    return dict(q=q, t=t, on=on, pre=pre, last_hour=last_hour)


def classes(markets, assets):
    """days x asset: True for a small coin (rank 61 and beyond among those above the floor)."""
    total = np.zeros((len(markets[0][0]["q"]), len(assets)))
    some, above = np.zeros_like(total, dtype=bool), np.zeros_like(total, dtype=bool)
    for p, col in markets:
        for j, a in enumerate(col):
            total[:, a] += p["q"][:, j]
            some[:, a] |= p["on"][:, j]
            above[:, a] |= p["pre"][:, j]
    med = rolled(np.where(some, total, np.nan), 90, "median", 30)
    med = np.where(above, med, np.nan)
    order = np.argsort(np.where(np.isfinite(med), -med, np.inf), axis=1, kind="stable")
    rank = np.argsort(order, axis=1, kind="stable")
    return (rank >= 60) & np.isfinite(med)


def odd_size(p, col, small):
    with np.errstate(invalid="ignore", divide="ignore"):
        size = rolled(np.where(p["t"] > 0, p["q"] / p["t"], np.nan), 30, "median")
        own = np.where(p["pre"] & small[:, col], size, np.nan)
        some = np.isfinite(own).any(axis=1)
        mid = np.full(len(own), np.nan)
        mid[some] = np.nanmedian(own[some], axis=1)
        rel = own / mid[:, None]
        return p["pre"] & ((rel > 5) | (rel < 0.2))


def made_volume(quote, pre, rows):
    """Flag of 2022 to 2024: rank correlation of hourly dollars with the size of the hourly return
    over 720 hours below 0.10. Closes of the development tables only."""
    close = np.asarray(np.load(DEV / "um_60" / "close.npy"), dtype=float)
    level = pd.DataFrame(close.T).ffill(limit=120).to_numpy().T
    with np.errstate(invalid="ignore", divide="ignore"):
        size = np.abs(level[:, 1:] / level[:, :-1] - 1)
    size = np.nan_to_num(np.hstack([np.full((len(close), 1), np.nan), size]))
    del close, level
    out = np.zeros_like(pre)
    n = len(size)
    m, scale = 719 / 2, 720 * (720 * 720 - 1) / 12

    def ranks(x):
        return np.argsort(np.argsort(x, axis=1, kind="stable"), axis=1, kind="stable") - m
    for d in rows:
        cols = np.flatnonzero(pre[d, :n])
        if not len(cols):
            continue
        end = 24 * d + 24
        a = ranks(quote[cols, end - 720:end])
        b = ranks(size[cols, end - 720:end])
        out[d, cols] = (a * b).sum(axis=1) / scale < 0.10
    return out


def sister(q, trades, hs_mid, days):
    """coin_neutral's own filter at midnight."""
    close = rolled(trades.T > 0, 25, "max", 1)[np.arange(days) * 24 + 23] > 0     # ffill 24 h
    old = np.cumsum(close, axis=0) >= 60
    med = rolled(q, 30, "median")
    with np.errstate(invalid="ignore"):
        ok = (med >= 1e7) & old & close & np.isfinite(hs_mid)
    order = np.argsort(np.where(ok, -med, np.inf), axis=1, kind="stable")
    return ok & (np.argsort(order, axis=1, kind="stable") < 60), old


# ------------------------------------------------------------------------- the parent's step 1
def step1(assets):
    parts = []
    for f in (STORE / "crypto_models" / "run" / "forecasts.npz", READ / "forecasts.npz"):
        z = np.load(f)
        times = pd.DatetimeIndex(z["times"])
        code = np.array([assets.index(str(n).split("/")[1]) if str(n).split("/")[1] in assets
                         else -1 for n in z["names"]])
        parts.append((times[z["m"]], code[z["i"]], times))
    stamps = parts[0][2].append(parts[1][2])
    x = np.zeros((len(stamps), len(assets)), dtype=bool)
    for when, a, _ in parts:
        r = stamps.get_indexer(when)
        x[r[a >= 0], a[a >= 0]] = True
    return pd.DataFrame(x, index=stamps)


def in_window(s1, mids, lo, hi, left_open):
    """mids x asset: in step 1 at a decision of [h + lo, h + hi] (left_open: (h + lo, h + hi])."""
    c = np.vstack([np.zeros((1, s1.shape[1])), np.cumsum(s1.to_numpy(), axis=0)])
    a = s1.index.searchsorted(mids + lo, side="right" if left_open else "left")
    b = s1.index.searchsorted(mids + hi, side="right")
    return (c[b] - c[a]) > 0


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    c = coins()
    um, um_old = c["um"]
    spot, spot_old = c["spot"]
    assets = sorted(set(um["asset"]) | set(spot["asset"]))
    ucol = np.array([assets.index(a) for a in um["asset"]])
    scol = np.array([assets.index(a) for a in spot["asset"]])
    trades = hourly("um", "trades", len(um), um_old)
    quote = hourly("um", "quote", len(um), um_old)
    hs = hourly("um", "hs", len(um), um_old)
    strades = hourly("spot", "trades", len(spot), spot_old)
    squote = hourly("spot", "quote", len(spot), spot_old)
    days = trades.shape[1] // 24
    mids = ZERO + pd.to_timedelta(np.arange(days) + 1, unit="D")     # midnight that ends day d
    at = np.flatnonzero((mids >= FIRST) & (mids <= LAST))
    ends = np.arange(days) * 24 + 23
    dev_rows = [d for d in at if mids[d] <= pd.Timestamp("2025-01-01")]

    s1 = step1(assets)
    mates = {  # the parent's step 1 of the week up to h, both ends in
        "main": in_window(s1, mids, -WEEK, 0 * HOUR, False),
        "open_left": in_window(s1, mids, -WEEK, 0 * HOUR, True),
        "from_2022": in_window(s1[s1.index >= FIRST], mids, -WEEK, 0 * HOUR, False),
        "at_h": in_window(s1, mids, 0 * HOUR, 0 * HOUR, False),
        # seven midnights of eligibility, one less than the text asks: gives the plan's table
        "six_days": in_window(s1, mids, -6 * DAY, 0 * HOUR, False),
    }
    later = in_window(s1, mids, 0 * HOUR, WEEK, True)

    spot_parts = size_parts(squote, strades)
    filled = fill_holes(trades, hs, strades, um, spot)
    built = {}
    for name, (tr, h) in (("filled", filled), ("unfilled", (trades, hs))):
        p = size_parts(quote, tr)
        small = classes([(spot_parts, scol), (p, ucol)], assets)
        alone = classes([(p, ucol)], assets)
        odd = odd_size(p, ucol, small)
        priced = np.isfinite(h[:, ends].T)
        corr = made_volume(quote, p["pre"] & (p["q"] > -1), dev_rows)
        age = np.cumsum(p["on"], axis=0) >= 60
        sis, old = sister(p["q"], tr, h[:, ends].T, days)
        built[name] = dict(p=p, odd=odd, odd_alone=odd_size(p, ucol, alone), corr=corr,
                           priced=priced, age=age, sis=sis, age_closes=old, trades=tr)

    def the_list(tables="filled", parent="main", last_hour=True, corr=True, odd="odd",
                 age="age", sister_on=True):
        b = built[tables]
        p = b["p"]
        size = p["pre"] & ~b[odd]
        if corr:
            size = size & ~b["corr"]
        if last_hour:
            size = size & p["last_hour"]
        x = size & b[age] & p["on"] & b["priced"] & ~mates[parent][:, ucol]
        return x & ~b["sis"] if sister_on else x

    # the start of each span without the parent's rows of the year before
    for year in (2022, 2025):
        new = pd.Timestamp(f"{year}-01-01")
        mates[f"no_rows_before_{year}"] = in_window(s1[s1.index >= new], mids, -WEEK, 0 * HOUR,
                                                    False)
        m = (mids >= new) & (mids < new + 8 * DAY)
        print(year, "first 8 midnights:", the_list()[m].sum(1).tolist(), "without earlier rows:",
              the_list(parent=f"no_rows_before_{year}")[m].sum(1).tolist())
    lst = the_list()
    n = pd.Series(lst[at].sum(axis=1), mids[at])
    q = n.index.to_period("Q")
    table = n.groupby(q).agg(["median", "min", "mean", "max"])
    table["days_below_20"] = (n < 20).groupby(q).sum()
    print(table.to_string())

    variants = {}
    for name, kw in {"main": {}, "holes not filled": {"tables": "unfilled"},
                     "parent rows from 2022 only": {"parent": "from_2022"},
                     "window (h-7d, h]": {"parent": "open_left"},
                     "parent at h alone": {"parent": "at_h"},
                     "window of 6 days": {"parent": "six_days"},
                     "window of 6 days, holes not filled": {"parent": "six_days",
                                                            "tables": "unfilled"},
                     "no trade in the last hour asked": {"last_hour": False},
                     "no correlation flag": {"corr": False},
                     "classes from perpetuals alone": {"odd": "odd_alone"},
                     "age as 60 daily closes": {"age": "age_closes"},
                     "without the sister condition": {"sister_on": False}}.items():
        x = pd.Series(the_list(**kw)[at].sum(axis=1), mids[at])
        y = x.index.year
        variants[name] = {"coin_days": x.groupby(y).sum().to_dict(),
                          "median_by_quarter": x.groupby(q).median().tolist(),
                          "days_below_20": int((x < 20).sum()),
                          "differs_on_days": int((x != n).sum()),
                          "cells_that_differ": int((the_list(**kw)[at] != lst[at]).sum())}

    # --- the flag against made volume, 2022 to 2024 (to 31 December 2024, 00:00)
    dv = at[mids[at] <= pd.Timestamp("2024-12-31")]
    full, none = lst[dv], the_list(corr=False)[dv] | the_list(corr=False, odd="corr")[dv]
    b = built["filled"]
    base = (b["p"]["pre"] & b["p"]["last_hour"] & b["age"] & b["p"]["on"] & b["priced"]
            & ~mates["main"][:, ucol] & ~b["sis"])[dv]
    flag = {"before_flags": int(base.sum()),
            "taken_by_correlation": int((base & b["corr"][dv]).sum()),
            "taken_by_trade_size": int((base & b["odd"][dv]).sum()),
            "taken_by_either": int((base & (b["corr"][dv] | b["odd"][dv])).sum()),
            "list": int(full.sum())}
    yr = pd.Series(mids[dv].year)
    flag["by_year_share_taken"] = {
        int(y): float((base & (b["corr"][dv] | b["odd"][dv]))[yr == y].sum() / base[yr == y].sum())
        for y in yr.unique()}
    del none

    # --- inputs
    fund = hourly("um", "funding", len(um), um_old)
    paid = np.cumsum(fund != 0, axis=1, dtype=np.int32)
    paid_day = np.diff(np.hstack([np.zeros((len(um), 1), np.int32), paid[:, ends]]), axis=1).T > 0
    any_week = rolled(paid_day.astype(float), 7, "sum", 1)
    fine = json.loads((DEV / "um_5" / "done.json").read_text())["names"]
    row = np.array([list(um["coin"]).index(x) for x in fine])
    pos = {}
    for k in ("oi", "ls_all", "ls_top"):
        x = np.full((days, len(um)), np.nan, dtype=np.float32)
        old5 = np.load(DEV / "um_5" / f"{k}.npy", mmap_mode="r")
        new = np.load(NEW / f"um_{k}.npy", mmap_mode="r")
        k_dev = DEV_HOURS // 24
        x[np.ix_(np.arange(k_dev), row)] = np.asarray(old5[:, ends[:k_dev] * 12 + 11]).T
        x[k_dev:] = np.asarray(new[:, ends[k_dev:] - DEV_HOURS]).T
        pos[k] = x

    def at_h(x):
        return np.isfinite(x) & (x > 0)

    def week_before(x):
        y = np.zeros_like(x)
        y[7:] = x[:-7]
        return y
    have = {"funding: a stamp in the 7 days": any_week > 0,
            "funding: a stamp on each of the 7 days": any_week == 7,
            "open interest now": at_h(pos["oi"]),
            "open interest now and 7 days before": at_h(pos["oi"]) & week_before(at_h(pos["oi"])),
            "account ratio at h": at_h(pos["ls_all"]),
            "top traders ratio at h": at_h(pos["ls_top"])}
    qa = mids[at].to_period("Q")
    inputs = {}
    for k, x in have.items():
        hit = pd.Series((x[at] & lst[at]).sum(axis=1), mids[at]).groupby(qa).sum()
        of = n.groupby(qa).sum()
        inputs[k] = (hit / of).round(3)
    inputs = pd.DataFrame(inputs)
    print(inputs.T.to_string())

    # --- spot pair, the parent's week after, two contracts, names
    pair = um["asset"].isin(set(spot["asset"])).to_numpy()
    son = (daily(squote, strades)[2]).astype(float)
    spot30 = rolled(son, 30, "max", 1) > 0
    live_spot = np.zeros((days, len(assets)), dtype=bool)
    for j, a in enumerate(scol):
        live_spot[:, a] |= spot30[:, j]
    y = mids[at].year
    in_year = lambda x: pd.Series(x.sum(axis=1), y).groupby(level=0).sum()      # noqa: E731
    total = in_year(lst[at])
    spot_share = {
        "no spot series at all": (in_year(lst[at] & ~pair) / total).round(3).to_dict(),
        "no spot trade in the 30 days to h": (
            in_year(lst[at] & ~live_spot[at][:, ucol]) / total).round(3).to_dict()}
    after = lst[at] & later[at][:, ucol]
    n_after = pd.Series(after.sum(axis=1), mids[at])
    overlap = {"share_by_year": (in_year(after) / total).round(3).to_dict(),
               "a_day_median": n_after.groupby(y).median().to_dict(),
               "a_day_quantiles_10_90": [float(n_after.quantile(0.1)),
                                         float(n_after.quantile(0.9))],
               "a_day_max": int(n_after.max()),
               "a_day_median_by_quarter": n_after.groupby(qa).median().tolist()}
    twice, twice_names = 0, set()
    for d in at:
        cols = np.flatnonzero(lst[d])
        count = np.bincount(ucol[cols], minlength=len(assets))
        for a in np.flatnonzero(count > 1):
            twice += 1
            twice_names.add(assets[a])
    ever = np.flatnonzero(lst[at].any(axis=0))
    names = pd.DataFrame({"coin": um["coin"].to_numpy()[ever],
                          "asset": um["asset"].to_numpy()[ever],
                          "days": lst[at].sum(axis=0)[ever],
                          "first": [str(mids[at][np.argmax(lst[at][:, i])].date()) for i in ever],
                          "spot_series": pair[ever]})
    names.to_csv(out / "names.csv", index=False)
    pd.DataFrame(lst[at], index=mids[at], columns=um["coin"]).to_parquet(out / "list.parquet")
    n.to_csv(out / "count_by_day.csv")
    table.to_csv(out / "by_quarter.csv")
    inputs.to_csv(out / "inputs.csv")
    res = {"by_quarter_median": table["median"].tolist(), "by_quarter_min": table["min"].tolist(),
           "days_below_20_by_year": (n < 20).groupby(n.index.year).sum().to_dict(),
           "first_week_2022": n.iloc[:8].tolist(),
           "first_week_2025": n.loc["2025-01-01":"2025-01-08"].tolist(),
           "variants": variants, "flag": flag, "spot": spot_share,
           "parent_within_7_days_after": overlap,
           "two_contracts_coin_days": twice, "two_contracts_assets": sorted(twice_names),
           "contracts_ever": int(len(ever)), "assets_ever": int(names["asset"].nunique()),
           "listed_without_5m_tables": sorted(set(names["coin"][ever < um_old]) - set(fine))}
    (out / "recount.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps(res, default=str))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
