# ruff: noqa: E501
"""Round crypto-r03: what is there to count on the two exchanges, before any rule.

    python r03_count.py panel      both sides hour by hour, saved in the scratch folder $CR3
    python r03_count.py count

State (both sides know it): size, life and spread of the gap in funding, half-spreads, dollars traded, number of cases.
Outcome (kept apart): changes of the price gap appear only as a scatter, centred within each half-year and coin; no mean, no sign, no sum of funding and
price, nothing chosen by a signal and then held. The ceiling at the end is chosen with full knowledge of the future, so no rule can reach it.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts"))
STORE = Path(os.environ["QUANTDESK_STORE"])
DEV = STORE / "nl_results/crypto_base/dev"
CR3 = Path(os.environ["CR3"])
HOURLY = pd.Timestamp("2023-06-08 01:00")     # first hourly payment on Hyperliquid; every eight hours before
END = pd.Timestamp("2025-01-01")
YEAR = 365


def panel() -> None:
    h = pd.concat([pd.read_parquet(f) for f in sorted((STORE / "ext/cr_hl_state/state").glob("*.parquet"))])
    h = h[h.hour <= END]
    c = pd.read_csv(DEV / "coins.csv").query("market == 'um'").reset_index(drop=True)
    grid = pd.date_range("2020-01-01 01:00", END, freq="h")
    names = pd.Index(sorted(h.coin.unique()))
    hours = pd.date_range(h.hour.min(), END, freq="h")
    at = grid.get_indexer(hours)
    bn = {k: np.load(DEV / f"um_60/{k}.npy", mmap_mode="r") for k in ("close", "quote", "funding", "hs")}
    assert bn["close"].shape == (len(c), len(grid)), (bn["close"].shape, len(c), len(grid))
    pick = lambda k, i: np.asarray(bn[k][i, at[0]:at[-1] + 1], dtype="float64")  # noqa: E731
    H = {k: h.pivot(index="hour", columns="coin", values=k).reindex(index=hours, columns=names)
         for k in ("mid_px", "oracle_px", "mark_px", "funding", "open_interest", "day_ntl_vlm", "gap_h", "basis_h", "premium_h", "mark_low", "mark_high")}
    fine = __import__("json").loads((DEV / "um_5/done.json").read_text())["names"]
    oi5 = np.load(DEV / "um_5/oi.npy", mmap_mode="r")
    H["mid_px"] = H["mid_px"].where(H["mid_px"] > 0)
    out: dict[str, dict] = {k: {} for k in ("close", "quote", "funding", "hs", "oi")}
    rows = []
    for n in names:
        sym = ("1000" + n[1:] if n.startswith("k") else n) + "USDT"
        old = {"RNDR": "RENDER", "RENDER": "RNDR", "MATIC": "POL", "POL": "MATIC", "FTM": "S", "kLUNC": "1000LUNC"}.get(n)
        cand = c.index[(c.symbol == sym) | (c.symbol == f"{old}USDT")] if n in ("RNDR", "RENDER") else c.index[c.symbol == sym]
        best = None
        for i in cand:
            r = pick("close", i) / H["mid_px"][n].to_numpy()
            ok = np.isfinite(r)
            if ok.sum() > 24:
                rows.append((n, c.coin[i], int(ok.sum()), float(np.nanmedian(r))))
                if abs(np.nanmedian(r) - 1) < 0.02 and (best is None or ok.sum() > best[1]):
                    best = (i, ok.sum())
        if best is None:
            rows.append((n, None, 0, np.nan))
            continue
        i = best[0]
        for k in ("close", "quote", "funding", "hs"):
            out[k][n] = pick(k, i)
        if c.coin[i] in fine:
            out["oi"][n] = np.asarray(oi5[fine.index(c.coin[i]), 11::12][at[0]:at[-1] + 1], dtype="float64")
    pd.DataFrame(rows, columns=["hl", "binance", "hours", "ratio"]).to_csv(CR3 / "names.csv", index=False)
    for k in ("mid_px", "oracle_px", "mark_px", "mark_low", "mark_high"):         # a few hours hold zero instead of a price
        H[k] = H[k].where(H[k] > 0)
    f = H["funding"].copy()
    early = hours < HOURLY
    f[early & (hours.hour % 8 != 0)] = 0.0
    H["funding"] = f
    keep = list(out["close"])
    for k, v in H.items():
        v[keep].to_parquet(CR3 / f"hl_{k}.parquet")
    for k, v in out.items():
        pd.DataFrame(v, index=hours).reindex(columns=keep).to_parquet(CR3 / f"bn_{k}.parquet")
    print("names on Hyperliquid", len(names), "with the same coin on Binance", len(keep))
    print("not matched:", [n for n in names if n not in keep])


def half(i: pd.DatetimeIndex) -> pd.Index:
    return pd.Index([f"{d.year}H{1 if d.month < 7 else 2}" for d in i - pd.Timedelta(seconds=1)])   # a day is labelled by its end


def count(least: str = "0.25") -> None:
    P = {f.stem: pd.read_parquet(f) for f in CR3.glob("??_*.parquet")}
    both = P["hl_mid_px"].notna() & P["bn_close"].notna()
    day = lambda x, how="sum": getattr(x.resample("1D", closed="right", label="right"), how)()  # noqa: E731
    usd = {"hl": P["hl_day_ntl_vlm"].resample("1D", closed="right", label="right").last(), "bn": day(P["bn_quote"])}
    thin = np.minimum(usd["hl"], usd["bn"]).rolling(14, min_periods=10).median()
    hours = day(both, "sum")
    on = (hours >= 23) | (hours >= 13).mul(pd.Series(hours.index >= "2024-08-01", hours.index), axis=0)        # from August to November 2024 the files end early on most days
    size = {f"{m}m": on & (thin >= m * 1e6) for m in (0.1, 0.25, 1, 5)}
    H = half(on.index)
    pd.set_option("display.width", 220, "display.max_columns", 40)

    print("\n== 1. Coins on both exchanges, last day of each month; with so many dollars a day (middle of 14 days) on the thinner side")
    t = pd.DataFrame({"both": on.sum(axis=1), **{k: v.sum(axis=1) for k, v in size.items()}})
    print(t.groupby(t.index.to_period("M")).last().T.to_string())

    print("\n== 2. Cost: half-spread in bp, middle coin-day by half-year")
    hs = {"hl": day(P["hl_gap_h"], "mean") / 2 * 1e4, "bn": day(P["bn_hs"], "mean") * 1e4}
    ok = size[f"{least}m"]
    print(f"### from here on: coins with {least} million dollars a day on the thinner exchange")
    for x, v in hs.items():
        s = v.where(ok).stack()
        print(x, s.groupby(half(s.index.get_level_values(0))).quantile([0.5, 0.9]).unstack().round(2).to_dict("index"))

    f = {"hl": day(P["hl_funding"].where(both)), "bn": day(P["bn_funding"])}
    short = (hours < 24).mul(pd.Series(hours.index > HOURLY, hours.index), axis=0)
    f["hl"] = f["hl"].where(~short, f["hl"] / hours * 24)                        # missing hours at the mean of the day's others
    print("coin-days with hours filled in this way, by half-year:", (short & on).sum(axis=1).groupby(H).sum().to_dict(), "of", on.sum(axis=1).groupby(H).sum().to_dict())
    d = (f["hl"] - f["bn"]).where(on) * YEAR
    print("\n== 3. Gap in funding, Hyperliquid less Binance, points a year of one leg")
    s = d.where(ok).stack()
    q = s.groupby(half(s.index.get_level_values(0)))
    print("one day, size without sign:\n", (q.apply(lambda v: v.abs().quantile([0.25, 0.5, 0.75, 0.9, 0.95, 0.99])).unstack() * 100).round(1).to_string())
    w = d.rolling(7, min_periods=7).mean()
    s7 = w.where(ok).stack()
    q7 = s7.groupby(half(s7.index.get_level_values(0)))
    print("mean of 7 days, without sign:\n", (q7.apply(lambda v: v.abs().quantile([0.25, 0.5, 0.75, 0.9, 0.95, 0.99])).unstack() * 100).round(1).to_string())
    print("share of coin-days on which Hyperliquid is dearer:", q7.apply(lambda v: (v > 0).mean()).round(2).to_dict())
    for x in ("hl", "bn"):
        z = (f[x] * YEAR * 100).where(ok).stack()
        print(f"funding of {x}, points a year, quartiles:", z.groupby(half(z.index.get_level_values(0))).quantile([0.25, 0.5, 0.75, 0.95]).unstack().round(1).to_dict("index"))

    print("\n== 4. Cases: 7-day mean gap beyond the bar; a case ends when the 7-day mean falls under 3 points or turns, a new one needs that end")
    for bar in (0.10, 0.20, 0.30, 0.50, 1.0):
        rows = []
        for n in w.columns:
            v, o = w[n].to_numpy(), ok[n].to_numpy()
            side, start = 0, None
            for i in range(len(v)):
                if side and (not np.isfinite(v[i]) or side * v[i] < 0.03):
                    rows.append((w.index[start], n, side, i - start, False))
                    side = 0
                if not side and o[i] and np.isfinite(v[i]) and abs(v[i]) > bar:
                    side, start = int(np.sign(v[i])), i
            if side:
                rows.append((w.index[start], n, side, len(v) - start, True))
        c = pd.DataFrame(rows, columns=["day", "coin", "side", "life", "open"])
        by = c.groupby(half(pd.DatetimeIndex(c.day)))
        now = (w.abs() > bar) & ok
        print(f"beyond {bar:.0%}: cases {len(c)}, coins {c.coin.nunique()}, start weeks {c.day.dt.to_period('W').nunique()}, by half-year {by.size().to_dict()}, Hyperliquid dearer in {(c.side > 0).mean():.0%}; "
              f"life in days, middle {c.life.median():.0f}, quartiles {c.life.quantile(.25):.0f} to {c.life.quantile(.75):.0f}; coins beyond it on a day, middle {now.sum(axis=1).groupby(H).median().to_dict()}")

    print("\n== 5. How the gap lasts: slope of the mean of days 2 to N+1 after on the mean of the 7 days before, both centred within coin and half-year; and centred within half-year only")
    for n in (3, 7, 14, 28):
        later = d.rolling(n, min_periods=n).mean().shift(-n - 1)
        out = []
        for centre in ("coin", "all"):
            z = pd.DataFrame({"a": w.where(ok).stack(), "b": later.stack()}).dropna()
            g = [half(z.index.get_level_values(0))] + ([z.index.get_level_values(1)] if centre == "coin" else [])
            z = z - z.groupby(g).transform("mean")
            hh = half(z.index.get_level_values(0))
            out.append({k: round(float((v.a * v.b).sum() / (v.a**2).sum()), 2) for k, v in z.groupby(hh)})
        print(n, "days | within the coin", out[0], "| between coins", out[1])

    print("\n== 6. Drift of the price gap (middle of Hyperliquid's book over Binance's last trade), change over N days in bp, scatter centred within coin and half-year")
    g = np.log(P["hl_mid_px"] / P["bn_close"]).where(both)
    noon = g.loc[g.index.hour == 0]
    noon.index = noon.index.normalize()
    for n in (1, 7, 14, 28):
        z = ((noon.shift(-n) - noon) * 1e4).where(ok).stack()
        hh = half(z.index.get_level_values(0))
        z = z - z.groupby([hh, z.index.get_level_values(1)]).transform("mean")
        r = z.groupby(hh)
        print(n, "days: deviation", r.std().round(1).to_dict(), "| 1 and 99 of 100", r.quantile([0.01, 0.99]).round(0).unstack().to_dict("index"))
    lev = ((g - g.rolling(168, min_periods=100).median()) * 1e4).where(ok.reindex(g.index, method="ffill").fillna(False)).stack().abs()
    r = lev.groupby(half(lev.index.get_level_values(0)))
    print("distance of the hourly price gap from its middle of the past week, bp, quantiles:\n", r.quantile([0.5, 0.9, 0.99, 0.999]).unstack().round(1).to_string())
    print("hours beyond 30, 60, 100 bp by half-year:", {b: (lev > b).groupby(half(lev.index.get_level_values(0))).sum().to_dict() for b in (30, 60, 100)})

    print("\n== 7. How far the coin itself runs while a pair is held (highest and lowest price in N days, coin-days with a 7-day gap beyond 20 points)")
    hi, lo = day(P["hl_mark_high"], "max"), day(P["hl_mark_low"], "min")
    base = noon.index
    px = P["bn_close"].loc[P["bn_close"].index.hour == 0]
    px.index = base
    sel = ((w.abs() > 0.2) & ok).reindex(base).fillna(False)
    for n in (7, 14, 28):
        up = (hi.rolling(n).max().shift(-n) / px - 1).where(sel).stack()
        dn = (lo.rolling(n).min().shift(-n) / px - 1).where(sel).stack()
        print(n, "days: rises past 25, 50, 90%:", [round(float((up > b).mean() * 100), 1) for b in (0.25, 0.5, 0.9)], "falls past 25, 50%:", [round(float((dn < -b).mean() * 100), 1) for b in (0.25, 0.5)], "of 100 coin-days, n", len(up))

    print("\n== 8. Ceiling with full knowledge of the future funding (no rule can reach it): each block of N days the K coins with the largest gap of THAT block; points a year on all money, both legs paid in full")
    cost = 2 * (0.00045 + 0.0005) + 2 * (hs["hl"].where(ok).median(axis=1) + hs["bn"].where(ok).median(axis=1)).rolling(28, min_periods=5).median() * 1e-4
    print("round trip of a pair, bp of one leg, by half-year:", (cost.groupby(H).median() * 1e4).round(1).to_dict())
    for n in (7, 14, 28):
        b = d.where(ok).rolling(n, min_periods=n).mean().shift(-n).iloc[14::n]
        for k in (5, 10, 20):
            top = b.abs().apply(lambda r, k=k: r.nlargest(k).sum() / k if r.count() >= k else np.nan, axis=1)
            net = top - cost.reindex(top.index) * YEAR / n
            print(f"  {n} days, {k} coins: gross/2", (top.groupby(half(top.index)).mean() * 50).round(1).to_dict(), "| after costs/2", (net.groupby(half(net.index)).mean() * 50).round(1).to_dict())

    c = pd.read_csv(DEV / "coins.csv", parse_dates=["first"])
    spot = c[c.market == "spot"].groupby("asset")["first"].min()
    names = pd.read_csv(CR3 / "names.csv").dropna(subset="binance").drop_duplicates("hl", keep="last").set_index("hl").binance
    asset = {n: str(names[n]).split("/")[1 if "/" in str(names[n]) else 0] for n in d.columns}
    has = pd.DataFrame({n: d.index >= spot.get(asset[n], pd.Timestamp("2100")) for n in d.columns}, index=d.index)
    print("\n== 8b. The same ceiling when the long side may also be the coin itself at Binance (10 bp a side, no funding), only while Hyperliquid is short; coins with a spot market there:", int(has.iloc[-2].sum()), "of", d.shape[1])
    cost2, a2 = cost + 2 * 0.0005, (f["hl"].where(on) * YEAR).where(ok & has)
    for n in (14, 28):
        one = d.where(ok).rolling(n, min_periods=n).mean().shift(-n).iloc[14::n].abs().sub(cost.iloc[14::n] * YEAR / n, axis=0)
        two = a2.rolling(n, min_periods=n).mean().shift(-n).iloc[14::n].sub(cost2.iloc[14::n] * YEAR / n, axis=0)
        best = np.fmax(one, two)
        for k in (5, 10, 20):
            net = best.apply(lambda r, k=k: r.nlargest(k).clip(lower=0).sum() / k if r.count() >= k else np.nan, axis=1)
            print(f"  {n} days, {k} coins, after costs/2", (net.groupby(half(net.index)).mean() * 50).round(1).to_dict())
        print(f"  {n} days, every coin alike, before costs/2: gap", (d.where(ok).abs().mean(axis=1).groupby(H).mean() * 50).round(1).to_dict(), "| Hyperliquid's own funding, signed", (a2.mean(axis=1).groupby(H).mean() * 50).round(1).to_dict())

    print("\n== 9. Single payments at Binance (4 or 8 hours) so large that they pay a round trip alone")
    b = P["bn_funding"].where(both).abs()
    for bar in (0.002, 0.003, 0.005, 0.01):
        e = (b > bar).stack()
        e = e[e]
        i = e.index.get_level_values(0)
        print(f"beyond {bar:.1%}: payments", e.groupby(half(i)).size().to_dict(), "coins", e.index.get_level_values(1).nunique(), "days", i.normalize().nunique())


    second(P, ok, w, on, usd)


def second(P: dict, ok: pd.DataFrame, w: pd.DataFrame, on: pd.DataFrame, usd: dict) -> None:
    """The second question: cases and scatter only; every return is centred within its half-year before anything is measured."""
    days = ok.index
    px = P["bn_close"].loc[P["bn_close"].index.hour == 0].reindex(days)
    r = px.pct_change(fill_method=None)
    z = lambda e, sd, k=1.0: round(100 * norm.cdf(e / sd * k - 1.645))  # noqa: E731
    print("\n== 10. A coin after a wide gap in funding, against the mean coin: cases (a new one after 14 days) and scatter")
    for bar in (0.3, 0.5, 1.0):
        rows, last = [], {}
        for t, n in (w.where(ok).abs() > bar).stack().loc[lambda v: v].index:
            if (t - last.get(n, pd.Timestamp("2000"))).days >= 14:
                rows.append((t, n))
                last[n] = t
        for k in (3, 7, 14):
            f = px.shift(-k - 1) / px.shift(-1) - 1
            f = f.sub(f.where(ok).mean(axis=1), axis=0)
            x = pd.Series([f.at[t, n] for t, n in rows], index=pd.DatetimeIndex([t for t, _ in rows]), dtype=float).dropna()
            x = x - x.groupby(half(x.index)).transform("mean")
            wk = x.groupby(x.index.to_period("W")).sum()
            e = max(x.std() / len(x) ** 0.5, (wk**2).sum() ** 0.5 / len(x))
            print(f"beyond {bar:.0%}, {k} days: cases {len(x)} {x.groupby(half(x.index)).size().to_dict()}, weeks {len(wk)}, deviation {x.std():.1%}, error {e:.2%}, seen in 80 of 100 {2.49 * e:.1%}")
    print("\n== 11. Ranking the coins, best fifth long, worst fifth short, a seventh renewed each day, all money split between both sides")
    oi = {"hl": (P["hl_open_interest"] * P["hl_oracle_px"]), "bn": P["bn_oi"] * P["bn_close"]}
    oi = {k: v.resample("1D", closed="right", label="right").last().reindex(days) for k, v in oi.items()}
    share = np.log(oi["hl"] / oi["bn"]).replace([np.inf, -np.inf], np.nan)
    vol = np.log(usd["hl"].rolling(3).sum() / usd["bn"].rolling(3).sum())
    mom = px / px.shift(28) - 1
    S = {"gap in funding, 7 days": w, "change of open interest there against here, 7 days": share - share.shift(7), "change of trading there against here, 7 days": vol - vol.shift(7),
         "Binance funding alone, 7 days": (P["bn_funding"].resample("1D", closed="right", label="right").sum()).rolling(7).mean(), "strength of 28 days": mom}
    books = {}
    for k, v in S.items():
        v = v.where(ok & px.notna())
        q = v.rank(axis=1, pct=True)
        q = q.where(v.count(axis=1) >= 15)
        h = (q > 0.8).astype(float).div((q > 0.8).sum(axis=1), axis=0).fillna(0) - (q <= 0.2).astype(float).div((q <= 0.2).sum(axis=1), axis=0).fillna(0)
        h = h.rolling(7).mean().fillna(0) / 2
        b = (h.shift(2) * r).sum(axis=1)[h.shift(2).abs().sum(axis=1) > 0]
        b = b - b.groupby(half(b.index)).transform("mean")
        books[k] = b
        sd, yrs = b.std() * 365**0.5, len(b) / 365
        turn = h.diff().abs().sum(axis=1)[b.index].mean() * 365
        print(f"{k}: days {len(b)}, weeks {len(b) // 7}, deviation {sd:.0%} a year, seen in 80 of 100 {2.49 * sd / yrs**.5:.0%} a year (with two more years {2.49 * sd / (yrs + 2)**.5:.0%}); "
              f"chance for 20%: {z(0.2, sd / yrs**.5)}, 10%: {z(0.1, sd / yrs**.5)}; turned over {turn:.0f} times, cost at 7 bp {turn * 7e-4:.0%} a year; coins ranked {v.count(axis=1)[b.index].median():.0f}")
    print("overlap of the centred books:\n", pd.DataFrame(books).corr().round(2).to_string(header=False))
    print("\n== 12. Which exchange had the coin first (first hour with a price on each, coins on both)")
    a, b = P["hl_mid_px"].apply(lambda v: v.first_valid_index()), P["bn_close"].apply(lambda v: v.first_valid_index())
    lead = (b - a).dt.total_seconds() / 86400
    print("Hyperliquid at least a day earlier:", {n: round(v) for n, v in lead[lead >= 1].sort_values().items()}, "| Binance at least a day earlier, listed there within the period:", int(((lead <= -1) & (b > P["hl_mid_px"].index[0])).sum()))


if __name__ == "__main__":
    {"panel": panel, "count": count}[sys.argv[1]](*sys.argv[2:])
