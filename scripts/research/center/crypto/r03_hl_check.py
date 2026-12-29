# ruff: noqa: E501
"""Checks of `ext/cr_hl_state` before its first use (protocol section 7). Prints nothing that could be a result of a rule."""

import glob
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

S = Path(os.environ["QUANTDESK_STORE"]) / "ext"
x = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(str(S / "cr_hl_state/state/*.parquet")))])
log = pd.DataFrame([json.loads(z) for z in open(S / "cr_hl_state/provenance.jsonl")]).drop_duplicates("day", keep="last").set_index("day")
print("rows", len(x), "coins", x.coin.nunique(), "hours", x.hour.min(), "to", x.hour.max(), "| size kept, MB", round(sum(Path(f).stat().st_size for f in glob.glob(str(S / "cr_hl_state/state/*"))) / 1e6))
print("days read", len(log), "without a file", log.index[log.bytes == 0].tolist(), "| days with less than 1,400 minutes", {d: int(m) for d, m in log.minutes.items() if m < 1400})
print("rows twice", int(log.twice.sum()), "outside their day", int(log.outside_the_day.sum()), "| coin and hour twice", int(x.duplicated(["coin", "hour"]).sum()))
hours = pd.date_range(x.hour.min(), x.hour.max(), freq="h")
print("hours without any coin", len(hours.difference(x.hour.unique())), [str(h) for h in hours.difference(x.hour.unique())][:20])
late = x.hour - x.time > pd.Timedelta(minutes=5)
print("last state more than 5 minutes before the hour:", int(late.sum()))
print("empty:", x.isna().sum()[lambda v: v > 0].to_dict(), "| not above zero:", {c: int((x[c] <= 0).sum()) for c in ("mark_px", "oracle_px", "mid_px", "impact_bid_px", "impact_ask_px")}, "open interest zero", int((x.open_interest <= 0).sum()))
print("largest hourly rate, absolute, by half-year:", x.assign(h=[f"{t.year}H{1 if t.month < 7 else 2}" for t in x.hour]).groupby("h").funding.apply(lambda v: float(v.abs().max())).round(5).to_dict())
gone = x.groupby("coin").hour.max()
print("coins that ended before the last month:", {c: str(t.date()) for c, t in gone.items() if t < x.hour.max() - pd.Timedelta(days=31)})
w = x.pivot(index="hour", columns="coin", values="mark_px")
w = w.where(w > 0)
zero = x[x.mark_px <= 0]
print("mark price zero:", zero.groupby(zero.hour.astype(str)).coin.apply(len).to_dict(), "| no price on either side:", x[x.mid_px <= 0].groupby("coin").size().to_dict())
j = np.log(w).diff().abs().stack()
print("hourly jumps beyond 1.5 times:", {(str(a), b): round(float(np.exp(v)), 2) for (a, b), v in j[j > np.log(1.5)].items()})

print("\nSecond source, the exchange's own interface: rate paid")
for c in ("BTC", "ETH", "ATOM", "DYDX", "MATIC"):
    f = pd.read_parquet(S / f"hyperliquid_perps/{c}USDT_funding.parquet").rate
    f.index = f.index.round("h")
    f = f[~f.index.duplicated()]
    h = x[x.coin == c].set_index("hour").funding
    z = pd.DataFrame({"a": h, "b": f}).dropna()
    print(f"  {c}: {len(z)} payments, correlation {z.a.corr(z.b):.5f}, middle difference {(z.a - z.b).abs().median() * 1e4:.4f} bp, 99 of 100 {(z.a - z.b).abs().quantile(.99) * 1e4:.4f} bp, sums {z.a.sum():.4f} {z.b.sum():.4f}; "
          f"rate at the BEGINNING of the hour {z.b.corr(x[x.coin == c].set_index('hour').funding_first):.3f}")
print("closes of the day against the interface")
r = []
for f in sorted((S / "hyperliquid_perps").glob("*_day.parquet")):
    n = f.name.removesuffix("USDT_day.parquet")
    n = "k" + n[4:] if n.startswith("1000") else n
    if n in w:
        z = pd.DataFrame({"a": x[x.coin == n].set_index("hour").mid_px, "b": pd.read_parquet(f).close}).dropna()
        z = z[z.index < "2025-01-01"]
        r.append((n, len(z), ((z.a / z.b - 1).abs() * 1e4).median(), (np.log(z.a / z.b).abs() > 0.02).sum()))
r = pd.DataFrame(r, columns=["coin", "days", "mid", "far"])
print(f"  {len(r)} coins, {r.days.sum()} days, middle difference {r.mid.median():.1f} bp, coins above 20 bp {r[r.mid > 20].coin.tolist()}, days further apart than 2%: {r.far.sum()} {r[r.far > 0].set_index('coin').far.to_dict()}")

print("\nWhich order size stands behind the two impact prices? Half their distance over half the cost of buying and selling in the order book, middle coin")
for f in sorted((S / "cr_hl_state/book").glob("*.parquet")):
    b = pd.read_parquet(f).set_index("coin")
    t = pd.Timestamp(f.stem[:8]) + pd.Timedelta(hours=int(f.stem[-2:]) + 1)
    z = b.join(x[x.hour == t].set_index("coin").gap_h)
    z["half"] = z.gap_h / 2 * 1e4
    o = z.drop(["BTC", "ETH"])
    print(f"  {f.stem}: coins {len(o)}", {k: round(float((o.half / o[k]).median()), 2) for k in ("top", "usd2500", "usd6000", "usd20000")}, "BTC, ETH against 20,000:", (z.half / z.usd20000)[["BTC", "ETH"]].round(2).tolist(),
          "| cost of 2,500 dollars, bp, middle and 90 of 100:", o.usd2500.quantile([.5, .9]).round(1).tolist(), "best price", o.top.quantile([.5, .9]).round(1).tolist())
