"""Checker's own count, part A: funding gap Hyperliquid minus Binance, 2023-2024.

Reads Binance files dated 2024 or earlier only.
"""

from __future__ import annotations

import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r03_checker_bn as bn  # noqa: E402

HOURLY_FROM = pd.Timestamp("2023-06-08 01:00")
HOLE = (pd.Timestamp("2024-08-11"), pd.Timestamp("2024-12-15"))
LAST_DAY = pd.Timestamp("2024-12-30")  # 31 Dec needs a payment from a 2025 file
EXTRA = {"kDOGS": "DOGSUSDT", "kNEIRO": "NEIROUSDT"}  # Binance quotes these per unit
FLOOR = 250_000.0


def half(d: pd.DatetimeIndex | pd.Series) -> pd.Series:
    d = pd.DatetimeIndex(d)
    return d.year.astype(str) + np.where(d.month <= 6, "H1", "H2")


def load_hl() -> pd.DataFrame:
    files = sorted(glob.glob(str(bn.EXT / "cr_hl_state/state/*.parquet")))
    cols = ["coin", "hour", "funding", "day_ntl_vlm", "mark_px"]
    a = pd.concat([pd.read_parquet(f, columns=cols) for f in files], ignore_index=True)
    a["day"] = (a.hour - pd.Timedelta(hours=1)).dt.floor("D")
    early = a.hour < HOURLY_FROM
    a["paid"] = ~early | a.hour.dt.hour.isin([0, 8, 16])
    a["pay"] = a.funding.where(a.paid)
    return a.sort_values(["coin", "hour"])


def hl_days(a: pd.DataFrame, fill: bool = True) -> pd.DataFrame:
    g = a.groupby(["coin", "day"]).agg(
        hours=("funding", "count"), npay=("pay", "count"), sum=("pay", "sum"),
        usd=("day_ntl_vlm", "last"), px=("mark_px", "last")).reset_index()
    hole = g.day.between(*HOLE)
    ok = np.where(hole, g.hours >= 13, g.hours >= 23)
    hourly = g.day >= pd.Timestamp("2023-06-08")
    scale = np.where(hourly, 24 / g.hours, 3 / g.npay.clip(lower=1))
    g["hl"] = np.where(ok, g["sum"] * (scale if fill else 1.0), np.nan)
    return g


def bn_days(coin: str) -> tuple[pd.DataFrame, float]:
    """Binance daily funding, dollars and close per unit of the Hyperliquid coin."""
    unit = 1.0
    if coin in EXTRA:
        bn.RENAMES[coin] = [EXTRA[coin]]
        unit = 1000.0
    f = bn.funding(coin, "2023-04", "2024-12")
    k = bn.daily(coin, "2023-04", "2024-12")
    if f.empty or k.empty:
        return pd.DataFrame(), unit
    k = k[k.usd > 0]  # ended contracts keep flat bars and 1 bp payments
    j = k.merge(bn.full_days(f), on=["sym", "day"], how="left")
    j = j.sort_values("usd").drop_duplicates("day", keep="last")
    j.loc[~j.full.eq(True), "bn"] = np.nan
    j["close"] = j.close * unit
    return j[["day", "bn", "usd", "close", "sym", "n"]], unit


def panel(hl: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    parts, names = [], []
    for coin, h in hl.groupby("coin"):
        b, unit = bn_days(coin)
        if b.empty:
            names.append((coin, "no Binance file", np.nan, 0))
            continue
        j = h.merge(b, on="day", how="inner", suffixes=("", "_bn"))
        j = j[(j.day <= LAST_DAY) & (j.usd > 0)]
        if j.empty:
            names.append((coin, "no common day", np.nan, 0))
            continue
        ratio = float((j.px / j.close).median())
        bad = abs(ratio - 1) > 0.02
        names.append((coin, "price differs" if bad else "ok", ratio, len(j)))
        if not bad:
            parts.append(j)
    p = pd.concat(parts, ignore_index=True)
    p["gap"] = (p.hl - p.bn) * 365 * 100
    return p, pd.DataFrame(names, columns=["coin", "why", "ratio", "days"])


def wide(p: pd.DataFrame, col: str) -> pd.DataFrame:
    idx = pd.date_range(p.day.min(), p.day.max())
    return p.pivot(index="day", columns="coin", values=col).reindex(idx)


def stats(p: pd.DataFrame, lag_vol: int = 0, strict: bool = False, win: int = 7):
    gap, hu, bu = wide(p, "gap"), wide(p, "usd"), wide(p, "usd_bn")
    low = hu.where(hu.notna() & bu.notna()).clip(upper=bu)
    med = low.shift(lag_vol).rolling(14, min_periods=10).median()
    counts = med >= FLOOR
    g7 = gap.rolling(win, min_periods=win).mean()
    if strict:
        counts = counts.astype(float).rolling(win, min_periods=win).min() == 1
    g = g7.where(counts)
    rows = {}
    for h in sorted(set(half(g.index))):
        x = g[half(g.index) == h].dropna(how="all")
        v = x.stack()
        five, ten, dear, few = [], [], [], 0
        for _, r in x.iterrows():
            r = r.dropna()
            order = r.abs().sort_values(ascending=False)
            five.append(order.iloc[:5].mean())
            ten.append(order.iloc[:10].mean())
            dear.extend((r[order.index[:10]] > 0).tolist())
            few += len(r) < 10
        rows[h] = {"mid_abs": v.abs().median(), "top5": np.mean(five), "top10": np.mean(ten),
                   "hl_dearer10": np.mean(dear), "coin_days": len(v), "days": len(x),
                   "days_under10": few}
    return pd.DataFrame(rows).T, counts, gap


def ceiling(p: pd.DataFrame, need: int = 10, by: str = "mid") -> pd.DataFrame:
    _, counts, gap = stats(p)
    x = gap.where(counts)
    out = []
    for off in range(14):
        vals = []
        for s in range(off, len(x) - 13, 14):
            blk = x.iloc[s:s + 14]
            m = blk.mean()[blk.count() >= need].abs().sort_values(ascending=False)
            if m.empty:
                continue
            at = blk.index[{"mid": 7, "start": 0, "end": 13}[by]]
            vals.append((half([at])[0], m.iloc[:10].mean() / 2))
        out.append(pd.DataFrame(vals, columns=["h", "v"]).groupby("h").v.mean())
    return pd.DataFrame(out)


def coins_at_end(p: pd.DataFrame) -> pd.DataFrame:
    _, counts, gap = stats(p)
    rows = {}
    for d in ["2023-06-30", "2023-12-31", "2024-06-30", "2024-12-30"]:
        d = min(pd.Timestamp(d), gap.index[-1])
        rows[str(d.date())] = {"both": int((p.day == d).sum()), "count": int(counts.loc[d].sum())}
    return pd.DataFrame(rows).T


def interface(a: pd.DataFrame) -> None:
    for c in ["BTC", "ETH", "ATOM", "DYDX", "MATIC"]:
        i = pd.read_parquet(bn.EXT / f"hyperliquid_perps/{c}USDT_funding.parquet")
        i.index = i.index.round("h")
        j = a[(a.coin == c)].set_index("hour")[["funding", "paid"]].join(i, how="inner")
        j = j[j.paid & (j.index <= "2025-01-01")]
        d = (j.funding - j.rate).abs()
        only = i[(i.index >= a.hour.min()) & (i.index <= "2025-01-01")]
        print(c, "n", len(j), "of", len(only), "corr", round(j.funding.corr(j.rate), 5),
              "median|d| bp", round(d.median() * 1e4, 5), "max bp", round(d.max() * 1e4, 3),
              "over 0.1bp", int((d > 1e-5).sum()),
              "sum ratio", round(j.funding.sum() / j.rate.sum(), 5),
              "8h-era n", int((j.index < HOURLY_FROM).sum()),
              "8h-era max bp", round(d[j.index < HOURLY_FROM].max() * 1e4, 4))


def main() -> None:
    a = load_hl()
    hl = hl_days(a)
    p, names = panel(hl)
    print(names[names.why != "ok"].to_string(index=False))
    print(names.why.value_counts().to_string())
    p.to_parquet(sys.argv[1] + "/panel_a.parquet")
    pd.options.display.float_format = "{:.3f}".format
    main_t = stats(p)[0]
    print("\nMAIN\n", main_t.to_string())
    print("\ncoins\n", coins_at_end(p).to_string())
    c = ceiling(p)
    print("\nceiling/2 over 14 starts (need 10 days, block by midpoint)")
    print(c.agg(["min", "mean", "max"]).T.to_string())
    print("start 0:", c.iloc[0].round(3).to_dict())
    for need, by in [(14, "mid"), (1, "mid"), (10, "start")]:
        print(f"need {need} by {by}", ceiling(p, need, by).agg(["min", "max"]).T.round(2).to_dict())
    p_strict = p[~p.coin.isin(EXTRA)]
    variants = {
        "no kDOGS/kNEIRO": stats(p_strict),
        "volume median ends day before": stats(p, lag_vol=1),
        "coin counts on all 7 days": stats(p, strict=True),
        "single days, no 7-day mean": stats(p, win=1),
        "hole not filled to 24h": stats(panel(hl_days(a, fill=False))[0]),
    }
    for k, v in variants.items():
        print(f"\n{k}\n", v[0].iloc[:, :4].to_string())
    print("\ninterface")
    interface(a)


if __name__ == "__main__":
    main()
