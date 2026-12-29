"""Checker's own count, part B: the drawn Mondays of 2025 and 2026. Funding and dollars only.

Binance: fundingRate files and columns 0 and 7 of the daily bars. No price, no return.
"""

from __future__ import annotations

import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r03_checker_bn as bn  # noqa: E402

FLOOR = 250_000.0
MIN_HOURS = 13
PER_UNIT = {"kDOGS": "DOGSUSDT", "kNEIRO": "NEIROUSDT"}


def hl_table() -> pd.DataFrame:
    files = sorted(glob.glob(str(bn.EXT / "cr_hl_state/look/hl_*.parquet")))
    a = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    outside = (a.hour - pd.Timedelta(hours=1)).dt.floor("D") != a.day
    print("files", len(files), "rows", len(a), "double coin-hours",
          int(a.duplicated(["coin", "hour"]).sum()), "rows outside day", int(outside.sum()),
          "nan rate", int(a.rate.isna().sum()))
    a = a.sort_values(["coin", "hour"])
    g = a.groupby(["coin", "day"]).agg(hours=("rate", "count"), sum=("rate", "sum"),
                                       usd=("usd_day", "last")).reset_index()
    g["hl"] = np.where(g.hours >= MIN_HOURS, g["sum"] * 24 / g.hours, np.nan)
    print("coin-days", len(g), "under 24 hours", int((g.hours < 24).sum()),
          "under 13", int((g.hours < 13).sum()))
    return g


def bn_table(coins: list[str], extra: bool) -> tuple[pd.DataFrame, list[str]]:
    out, missing = [], []
    for c in coins:
        bn.RENAMES.pop(c, None)
        if extra and c in PER_UNIT:
            bn.RENAMES[c] = [PER_UNIT[c]]
        f = bn.funding(c, "2025-01", "2026-11")
        k = bn.daily(c, "2025-01", "2026-11", close=False)
        if f.empty or k.empty:
            missing.append(c)
            continue
        j = k[k.usd > 0].merge(bn.full_days(f), on=["sym", "day"], how="left")
        j = j.sort_values("usd").drop_duplicates("day", keep="last")
        out.append(j.assign(coin=c))
    return pd.concat(out, ignore_index=True), missing


def build(extra: bool = True, need_full: bool = True) -> tuple[pd.DataFrame, list[str]]:
    hl = hl_table()
    b, missing = bn_table(sorted(hl.coin.unique()), extra)
    p = hl.merge(b, on=["coin", "day"], how="inner", suffixes=("", "_bn"))
    if need_full:
        p.loc[~p.full.eq(True), "bn"] = np.nan
    p["gap"] = (p.hl - p.bn) * 365 * 100
    p["count"] = p.gap.notna() & (np.minimum(p.usd, p.usd_bn) >= FLOOR)
    return p, missing


def figures(p: pd.DataFrame, drop: tuple[str, ...] = (), on_t: bool = False) -> pd.DataFrame:
    days = sorted(p[p.gap.notna()].day.unique())
    by = {d: x.set_index("coin") for d, x in p[~p.coin.isin(drop)].groupby("day")}
    rows = []
    for i, d in enumerate(days):
        x = by[d]
        x = x[x["count"]]
        order = x.gap.abs().sort_values(ascending=False, kind="stable")
        r = {"day": d, "n": len(x), "top5": order.iloc[:5].mean(), "top10": order.iloc[:10].mean(),
             "dear5": (x.gap[order.index[:5]] > 0).mean(),
             "dear10": (x.gap[order.index[:10]] > 0).mean(), "dear_all": (x.gap > 0).mean()}
        if i:
            y = by[days[i - 1]]
            y = y[y["count"]]
            now = by[d]
            if on_t:
                now = now[now["count"]]
            pick = y.gap.abs().sort_values(ascending=False, kind="stable").index[:5]
            v = (np.sign(y.gap[pick]) * now.gap.reindex(pick)).dropna()
            r.update(next5=v.mean(), next5_n=len(v))
            wide = y.gap[y.gap.abs() > 20]
            w = np.sign(wide) * now.gap.reindex(wide.index)
            r.update(big=len(wide), seen=int(w.notna().sum()), stay=int((w > 20).sum()))
        rows.append(r)
    t = pd.DataFrame(rows)
    t["half"] = t.day.dt.year.astype(str) + np.where(t.day.dt.month <= 6, "H1", "H2")
    t["year"] = t.day.dt.year.astype(str)
    c = p[p["count"] & ~p.coin.isin(drop)]
    mid = {}
    for key in ["year", "half"]:
        lab = c.day.dt.year.astype(str)
        if key == "half":
            lab = lab + np.where(c.day.dt.month <= 6, "H1", "H2")
        mid.update(c.gap.abs().groupby(lab).median().to_dict())
    res = {}
    for key in ["year", "half"]:
        for name, s in t.groupby(key):
            res[name] = {
                "days": len(s), "coins_day": s.n.mean(), "mid_abs": mid[name],
                "top5": s.top5.mean(), "top10": s.top10.mean(), "next5": s.next5.mean(),
                "next5_n": int(s.next5_n.sum()), "dear5": s.dear5.mean(), "dear10": s.dear10.mean(),
                "dear_all": (c[c.day.isin(s.day)].gap > 0).mean(),
                "stay20": s.stay.sum() / s.seen.sum(), "stay20_all": s.stay.sum() / s.big.sum(),
                "big_n": int(s.big.sum()),
            }
    return pd.DataFrame(res)[sorted(res, key=lambda k: (len(k), k))]


def widest(p: pd.DataFrame) -> pd.DataFrame:
    c = p[p["count"]].assign(a=lambda x: x.gap.abs())
    top = c.sort_values(["day", "a"], ascending=[True, False]).groupby("day").head(5)
    top = top.assign(year=top.day.dt.year)
    s = top.groupby(["year", "coin"]).agg(times=("gap", "size"), mean_gap=("gap", "mean"),
                                          max_abs=("a", "max"), first=("day", "min"),
                                          last=("day", "max"), usd_hl=("usd", "median"),
                                          usd_bn=("usd_bn", "median"), ivmin=("ivmin", "min"))
    ends = {}
    for coin in s.index.get_level_values(1).unique():
        k = bn.daily(coin, "2025-01", "2026-11", close=False)
        k = k[k.usd > 0]
        ends[coin] = (str(k.day.min().date()), str(k.day.max().date()),
                      str(p[(p.coin == coin) & (p.usd > 0)].day.max().date()))
    for i, lab in enumerate(["bn_from", "bn_to", "hl_to"]):
        s[lab] = [ends[c_][i] for c_ in s.index.get_level_values(1)]
    return s.sort_values(["year", "times"], ascending=[True, False])


def ending(p: pd.DataFrame, days: int = 42) -> pd.DataFrame:
    """Drop coin-days within `days` of a contract's last traded day on either exchange."""
    last = p.day.max() - pd.Timedelta(days=7)
    out = p.copy()
    for col in ["usd", "usd_bn"]:
        end = out[out[col] > 0].groupby("coin").day.max()
        e = out.coin.map(end)
        out.loc[(e < last) & (e - out.day < pd.Timedelta(days=days)), "count"] = False
    return out


def extras(p: pd.DataFrame) -> None:
    global MIN_HOURS
    keys = ["days", "top5", "top10", "next5"]
    print("\nwithout coin-days within 42 days of a contract's end")
    print(figures(ending(p)).loc[keys].to_string())
    for drop in [("OM", "TON", "TST", "ZEREBRO"), ("OM", "TON", "TST", "ZEREBRO", "LIT", "GRAM")]:
        print("\nwithout", drop)
        print(figures(p, drop=drop).loc[keys].to_string())
    for hours in [4, 9, 23]:
        MIN_HOURS = hours
        q, _ = build()
        print(f"\nat least {hours} hours")
        print(figures(q).loc[keys].to_string())
    MIN_HOURS = 13
    lit = p[p.coin.isin(["LIT", "TON", "GRAM", "OM"]) & (p.usd > 0)]
    print(lit.groupby(["coin", lit.day.dt.to_period("Q")]).size().to_string())


def main() -> None:
    pd.options.display.float_format = "{:.3f}".format
    pd.options.display.width = 250
    p, missing = build()
    print("no Binance file:", len(missing), missing)
    traded = p.bn.isna() & (np.minimum(p.usd, p.usd_bn) >= FLOOR) & p.hl.notna()
    print("coin-days above floor lost to Binance completeness:", int(traded.sum()))
    print(p[traded].groupby("day").size().tail(8).to_string())
    lost = p[traded & (p.day < p.day.max())]
    print(lost[["coin", "day", "iv", "n"]].head(20).to_string(index=False))
    p.to_parquet(sys.argv[1] + "/panel_b.parquet")
    print("\nMAIN\n", figures(p).T.to_string())
    print("\nnext5 only if counting on the later day")
    print(figures(p, on_t=True).loc[["next5", "stay20"]].to_string())
    keys = ["mid_abs", "top5", "top10", "next5"]
    q, _ = build(extra=False)
    print("\nwithout kDOGS/kNEIRO")
    print(figures(q).loc[keys].to_string())
    q, _ = build(need_full=False)
    print("\nBinance days with any payment")
    print(figures(q).loc[keys].to_string())
    w = widest(p)
    w.to_csv(sys.argv[1] + "/widest_b.csv")
    print("\nnames among the five widest\n", w.to_string())
    extras(p)


if __name__ == "__main__":
    main()
