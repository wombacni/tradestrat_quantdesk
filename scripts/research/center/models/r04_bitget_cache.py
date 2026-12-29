# ruff: noqa: E501
"""models-r04: coins at Bitget without a perpetual at Binance, from the desk's own cache of 28 December 2026. No request, no price: only names, times and dollars.

The cache holds the most traded coin perpetuals of Bitget's WHOLE list (by dollars of the last day; shares and metals out), so it is not chosen by Binance.
python r04_bitget_cache.py <cache folder>"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r04_names import NO_COIN, canon  # noqa: E402

R04 = Path("/private/tmp/claude-501/s/348917095205/scratchpad/models-r04/quant")
bn = pd.read_parquet(R04 / "bn_days.parquet")
bn = bn[bn.usd > 0]
end = bn.day.max()
last = bn.assign(name=[canon("binance", s, d) for s, d in zip(bn.symbol, bn.day, strict=True)]).groupby("name").day.max()
rows = []
for f in sorted(Path(sys.argv[1]).glob("*.parquet")):
    u = pd.read_parquet(f, columns=["usd"]).usd
    d = u.groupby((u.index - pd.Timedelta(hours=1)).normalize()).agg(["sum", "size"])
    d = d[d["size"] == 4]["sum"]
    n = canon("bitget", f.stem, "2026-12-27")
    rows.append({"coin": n, "days": len(d), "to": d.index[-1].date() if len(d) else None, "last day": d.iloc[-1] if len(d) else 0, "median30": d.iloc[-30:].median(), "no_coin": n in NO_COIN or f.stem in {"USDCUSDT", "USDEUSDT", "EURUSDT"},
                 "binance_last": last.get(n)})
x = pd.DataFrame(rows)
x["live"] = pd.to_datetime(x.binance_last) >= end - pd.Timedelta(days=5)
c = x[~x.no_coin]
print("Binance list to", end.date(), "| cached coins", len(x), "| no coin", int(x.no_coin.sum()), "| smallest dollars of a day among them, million", round(x["last day"].min() / 1e6, 2), "| last days", x["to"].value_counts().to_dict())
for lo in (5e6, 2e6, 1e6, 5e5):
    a = c[c.median30 >= lo]
    old = a[a.days >= 30]
    print(f"at least {lo/1e6} million: {len(a)} coins, 30 days old {len(old)}, 60 days old {(a.days >= 60).sum()}; without Binance: {(~a.live).sum()}, 30 days old {(~old.live).sum()}")
print(c[~c.live][["coin", "days", "last day", "median30", "binance_last"]].sort_values("median30", ascending=False).round(0).to_string())
