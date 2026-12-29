# ruff: noqa: E501
"""The one look ordered on 29 December 2026: how wide is the gap in funding in 2025 and 2026? Funding only; no price, premium or return.

    python r03_look.py days            the drawn days (no file is opened)
    python r03_look.py before          the same table on 2023 and 2024, from the count's panels ($CR3): how one drawn day compares with the 7-day mean
    python r03_look.py load            coin, hour, rate and dollars a day of the drawn days, into ext/cr_hl_state/look
    python r03_look.py fading          how the gap of chosen coins fades day by day, 2023 and 2024 only
    python r03_look.py look            the table for 2025 and 2026
"""

from __future__ import annotations

import io
import json
import os
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).parent))
from r03_hl_load import get  # noqa: E402

STORE = Path(os.environ["QUANTDESK_STORE"])
OUT = STORE / "ext/cr_hl_state/look"
UM = STORE / "ext/crypto_archive/raw/data/futures/um/monthly"
DRAW = 20261229                  # fixed before the first file was opened; draws one day of the week
FIRST, LAST = pd.Timestamp("2025-01-01"), pd.Timestamp("2026-11-30")
LEAST = 250_000                  # dollars on that day on the thinner exchange
WIDE = 0.20


def drawn(first: pd.Timestamp = FIRST, last: pd.Timestamp = LAST) -> pd.DatetimeIndex:
    weekday = int(np.random.default_rng(DRAW).integers(7))
    d = pd.date_range(first, last)
    return d[d.day_of_week == weekday]


def symbol(n: str) -> list[str]:
    return ["1000" + n[1:] + "USDT", n[1:] + "USDT"] if n.startswith("k") and n[1:].isupper() else [n + "USDT", "1000" + n + "USDT"]


def load() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    seen = 0
    for d in drawn():
        target = OUT / f"hl_{d:%Y-%m-%d}.parquet"
        if target.exists():
            continue
        for day in (d, d + pd.Timedelta(days=1), d - pd.Timedelta(days=1)):       # a missing file: the day after, then the day before
            raw = get(f"v1.1/hyperliquid/parquet/asset_ctxs/date={day:%Y-%m-%d}/data.parquet") if day <= LAST else b""
            if raw:
                break
        else:
            print(d.date(), "no file")
            continue
        seen += len(raw)
        t = pq.ParquetFile(io.BytesIO(raw)).read(columns=["time", "coin", "funding", "day_ntl_vlm"]).to_pandas()
        t["time"] = pd.to_datetime(t.time, utc=True).dt.tz_localize(None)
        t = t[(t.time >= day) & (t.time < day + pd.Timedelta(days=1)) & ~t.coin.str.contains(":")].sort_values(["coin", "time"])
        t["hour"] = t.time.dt.floor("h") + pd.Timedelta(hours=1)
        x = t.groupby(["coin", "hour"], as_index=False).agg(rate=("funding", "last"), usd_day=("day_ntl_vlm", "last"))
        x["day"] = day
        x.to_parquet(target)
        time.sleep(0.3)
    print("days", len(list(OUT.glob("hl_*.parquet"))), "of", len(drawn()), "|", round(seen / 1e6), "MB read")
    names = sorted(set().union(*(pd.read_parquet(f, columns=["coin"]).coin.unique() for f in OUT.glob("hl_*.parquet"))))
    fund, usd, pair = [], [], {}
    for n in names:
        for s in symbol(n):
            files = [f for f in sorted((UM / "fundingRate" / s).glob("*.zip")) if "2025-01" <= f.stem[-7:] <= LAST.strftime("%Y-%m")] if (UM / "fundingRate" / s).is_dir() else []
            if files:
                pair[n] = s
                break
        else:
            continue
        for f in files:
            z = pd.read_csv(io.BytesIO(zipfile.ZipFile(f).read(zipfile.ZipFile(f).namelist()[0])))
            fund.append(pd.DataFrame({"coin": n, "hour": pd.to_datetime(z.calc_time, unit="ms").dt.round("h"), "rate": z.last_funding_rate}))
        for f in sorted((UM / "klines" / pair[n] / "1d").glob("*.zip")):
            if "2025-01" <= f.stem[-7:] <= LAST.strftime("%Y-%m"):
                z = pd.read_csv(io.BytesIO(zipfile.ZipFile(f).read(zipfile.ZipFile(f).namelist()[0])), usecols=[0, 7], header=None, dtype=str)   # opening time and dollars only
                z = z[z[0].str.isdigit()]
                usd.append(pd.DataFrame({"coin": n, "day": pd.to_datetime(z[0].astype("int64"), unit="ms"), "usd": z[7].astype(float)}))
    pd.concat(fund).drop_duplicates(["coin", "hour"]).to_parquet(OUT / "bn_funding.parquet")
    pd.concat(usd).drop_duplicates(["coin", "day"]).to_parquet(OUT / "bn_usd.parquet")
    (OUT / "names.json").write_text(json.dumps({"pairs": pair, "only on Hyperliquid": [n for n in names if n not in pair]}))
    print("coins on Hyperliquid", len(names), "with a perpetual at Binance", len(pair), "| not matched:", [n for n in names if n not in pair])


def table(gap: pd.DataFrame, thin: pd.DataFrame, per: pd.Index, title: str) -> pd.DataFrame:
    """`gap`: points a year of one leg on each drawn day (rows) and coin; `thin`: dollars that day on the thinner exchange."""
    g = gap.where(thin >= LEAST)
    out = {"days": pd.Series(1, g.index), "coins on both": g.count(axis=1), "gap of the middle coin": g.abs().median(axis=1)}
    before = g.shift(1)
    for k in (5, 10):
        now = g.abs().rank(axis=1, ascending=False, method="first") <= k
        old = before.abs().rank(axis=1, ascending=False, method="first") <= k
        out[f"{k} widest of the day"] = g.abs().where(now).mean(axis=1)
        kept = (gap * np.sign(before)).where(old)
        out[f"{k} widest a week before, gap then"] = before.abs().where(old).mean(axis=1)
        out[f"{k} widest a week before, gap now, same side"] = kept.mean(axis=1)
        out[f"{k} widest: million dollars a day, middle"] = (thin / 1e6).where(now).median(axis=1)
        out[f"{k} widest: Hyperliquid dearer"] = (g > 0).astype(float).where(now).mean(axis=1)
    wide = g.abs() > WIDE
    out["coins beyond 20 points"] = wide.sum(axis=1)
    for n in (1, 2, 4):
        later = gap.shift(-n).notna().any(axis=1)
        still = wide & (gap.shift(-n).abs() > WIDE) & (np.sign(gap.shift(-n)) == np.sign(gap))
        out[f"beyond 20 points: still, same side, {n} weeks later"] = (still.sum(axis=1) / wide.sum(axis=1).replace(0, np.nan)).where(later)
    t = pd.DataFrame(out)
    m = t.groupby(per).mean()
    m["days"] = t.days.groupby(per).sum()
    for c in m.columns:
        if "widest" in c and "million" not in c and "dearer" not in c or "middle coin" in c:
            m[c] *= 100
    print(f"\n{title}\n" + m.T.round(2).to_string())
    return t


def half(i: pd.DatetimeIndex) -> pd.Index:
    return pd.Index([f"{d.year}H{1 if d.month < 7 else 2}" for d in i])


def before() -> None:
    P = {k: pd.read_parquet(Path(os.environ["CR3"]) / f"{k}.parquet") for k in ("hl_funding", "bn_funding", "hl_day_ntl_vlm", "bn_quote", "hl_mid_px", "bn_close")}
    both = P["hl_mid_px"].notna() & P["bn_close"].notna()
    day = lambda x, how="sum": getattr(x.resample("1D", closed="right", label="left"), how)()  # noqa: E731   labelled by the day itself
    n = day(both)
    hl = day(P["hl_funding"].where(both)) / n.where(n >= 13) * 24
    gap = ((hl - day(P["bn_funding"])) * 365).loc["2023-06-09":"2024-12-31"]
    thin = np.minimum(day(P["hl_day_ntl_vlm"], "last"), day(P["bn_quote"])).reindex_like(gap)
    d = drawn(gap.index[0], gap.index[-1])
    table(gap.loc[d], thin.loc[d], half(d), "2023 and 2024, the same drawn day of the week")
    week = gap.rolling(7, min_periods=7).mean()
    five = lambda x: x.abs().where(thin >= LEAST).apply(lambda r: r.nlargest(5).mean(), axis=1) * 100  # noqa: E731
    a, b = five(gap), five(week)
    z = pd.DataFrame({"one day": a, "mean of 7 days": b}).dropna()
    m = z.groupby(half(z.index)).mean()
    m["ratio"] = m["one day"] / m["mean of 7 days"]
    y = z.loc["2024"].mean()
    print("\nFive widest, all days: one day against the mean of seven days\n" + m.round(2).to_string(), "\n2024 together: ratio", round(y["one day"] / y["mean of 7 days"], 3))


def fading() -> None:
    """2023 and 2024 only: the gap of coins chosen on day t, on the side it then had, on the days after. Funding alone, no price, no cost."""
    P = {k: pd.read_parquet(Path(os.environ["CR3"]) / f"{k}.parquet") for k in ("hl_funding", "bn_funding", "hl_day_ntl_vlm", "bn_quote", "hl_mid_px", "bn_close")}
    both = P["hl_mid_px"].notna() & P["bn_close"].notna()
    day = lambda x, how="sum": getattr(x.resample("1D", closed="right", label="left"), how)()  # noqa: E731
    n = day(both)
    gap = ((day(P["hl_funding"].where(both)) / n.where(n >= 13) * 24 - day(P["bn_funding"])) * 36500).loc["2023-06-09":"2024-12-31"]
    thin = np.minimum(day(P["hl_day_ntl_vlm"], "last"), day(P["bn_quote"])).reindex_like(gap)
    for name, x in (("of one day", gap), ("by the mean of seven days", gap.rolling(7, min_periods=7).mean())):
        v = x.where(thin >= LEAST)
        old = v.abs().rank(axis=1, ascending=False, method="first") <= 5
        rows = {"then": v.abs().where(old).mean(axis=1)}
        for j in (1, 2, 3, 5, 7, 10, 14, 21, 28):
            rows[f"day {j} after"] = (gap.shift(-j) * np.sign(v)).where(old).mean(axis=1)
        t = pd.DataFrame(rows)
        print(f"\nFive widest {name}: their gap on the days after, same side, points a year of one leg\n" + t.groupby(half(t.index)).mean().T.round(1).to_string())


def look() -> None:
    x = pd.concat([pd.read_parquet(f) for f in sorted(OUT.glob("hl_*.parquet"))])
    days = pd.DatetimeIndex(sorted(x.day.unique()))
    g = x.groupby(["day", "coin"]).agg(rate=("rate", "sum"), n=("rate", "count"), usd=("usd_day", "last"))
    whole = g.groupby("day").n.max() >= 13
    print("Mondays left out because the file holds fewer than 13 hours:", [str(t.date()) for t in whole.index[~whole]])
    g = g[g.n >= 13]
    days = whole.index[whole]
    hl, hl_usd = (g.rate / g.n * 24).unstack(), g.usd.unstack()
    b = pd.read_parquet(OUT / "bn_funding.parquet")
    b["day"] = (b.hour - pd.Timedelta(seconds=1)).dt.normalize()
    b = b[b.day.isin(days)].sort_values(["coin", "hour"])
    b["at"] = (b.hour - b.day).dt.total_seconds() / 3600
    b["step"] = b.groupby(["day", "coin"])["at"].diff().fillna(b["at"])
    q = b.groupby(["day", "coin"]).agg(rate=("rate", "sum"), step=("step", "max"), end=("at", "last"))
    bn = q.rate.where((q.step <= 8) & (q.end == 24)).unstack().reindex(days)              # only a full day of payments at Binance
    u = pd.read_parquet(OUT / "bn_usd.parquet")
    bn_usd = u[u.day.isin(days)].set_index(["day", "coin"]).usd.unstack().reindex(days)
    names = sorted(set(hl) & set(bn) & set(bn_usd))
    gap, thin = (hl[names] - bn[names]) * 365, np.minimum(hl_usd[names], bn_usd[names])
    print("drawn days", len(days), days[0].date(), "to", days[-1].date(), "| of them with fewer than 24 hours:", int((g.groupby("day").n.max() < 24).sum()))
    t = table(gap, thin, half(days), "2025 and 2026 by half-year")
    table(gap, thin, pd.Index([str(d.year) for d in days]), "by year")
    f = gap.where(thin >= LEAST).loc["2026"]
    who = f.stack()[(f.abs().rank(axis=1, ascending=False, method="first") <= 5).stack()]
    print("\ncoins among the five widest in 2026, number of days and middle gap:", {c: (len(v), round(float(v.median() * 100))) for c, v in sorted(who.groupby(level=1), key=lambda z: -len(z[1]))})
    y = t["5 widest of the day"].loc["2026"] * 100
    print(f"\nTHE FIGURE: five widest of the drawn day, 2026: {y.mean():.1f} points a year (deviation between days {y.std():.1f}, {len(y)} days, middle day {y.median():.1f})")
    for name in ("5 widest of the day", "5 widest a week before, gap now, same side", "10 widest a week before, gap now, same side"):
        for a, z in (("2025", "2025"), ("2026", "2026"), ("2025", "2026")):
            v = t[name].loc[a:z].dropna() * 100
            print(f"  {name}, {a} to {z}: {v.mean():.1f}, error {v.std() / len(v) ** 0.5:.1f}, middle {v.median():.1f}, {len(v)} days")
    print("days of 2026 at 28 points or more:", int((y >= 28).sum()), "| by month", y.groupby(y.index.month).mean().round(0).to_dict())


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "days":
        d = drawn()
        print(len(d), "days,", d[0].day_name(), d[0].date(), "to", d[-1].date())
    else:
        {"before": before, "fading": fading, "load": load, "look": look}[a]()
