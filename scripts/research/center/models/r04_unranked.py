# ruff: noqa: E501
"""models-r04: Binance perpetuals that the confirmed rule never ranked (no spot pair there, or spot too small). Names and dollars only: no price, no forecast value, no return.

Seen before by the sister (coin_neutral): the 60 with most dollars, 10 million at least, 60 days old; they are taken off."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r04_names import NO_COIN, canon, canon_all  # noqa: E402

R04 = Path("/private/tmp/claude-501/s/348917095205/scratchpad/models-r04/quant")
STORE = Path("/Users/wombacni/Documents/tradestrat_quantdesk/data/store/nl_results")
b = pd.read_parquet(R04 / "bn_days.parquet").query("usd > 0")
b["name"] = canon_all("binance", b.symbol, b.day)
b = b[~b.name.isin(NO_COIN) & (b.day <= "2026-11-30")]
usd = b.groupby(["day", "name"]).usd.sum().unstack()
med = usd.rolling(30, min_periods=30).median().where(usd.notna())
old = usd.notna().cumsum() >= 60
hit = np.zeros(usd.shape, dtype=bool)
ranked = pd.DataFrame(hit, index=usd.index, columns=usd.columns)
for f in (STORE / "crypto_models/run/forecasts.npz", STORE / "center/ml_coin_week_rank_v2/read/forecasts.npz"):
    z = np.load(f, allow_pickle=True)
    t, n, m, i = (z[k] for k in ("times", "names", "m", "i"))
    day = pd.DatetimeIndex(t[m]).normalize() - pd.Timedelta(days=1)          # decided at 00:00 on data to the day before
    keep = pd.DatetimeIndex(t[m]).hour == 0
    d = pd.DataFrame({"day": day[keep], "name": n[i[keep]]}).drop_duplicates()
    d["name"] = d.name.map({s: canon("spot", str(s).split("/")[0]) for s in d.name.unique()})
    d = d[d.day.isin(ranked.index) & d.name.isin(ranked.columns)]
    hit[ranked.index.get_indexer(d.day), ranked.columns.get_indexer(d.name)] = True
    print(f.parent.name, pd.DatetimeIndex(t).min().date(), pd.DatetimeIndex(t).max().date(), "coins a day", round(len(d) / d.day.nunique(), 1))
ok10 = (med >= 10e6) & old
sister = ok10 & (med.where(ok10).rank(axis=1, ascending=False) <= 60)
ranked = pd.DataFrame(hit, index=usd.index, columns=usd.columns)
out = {"ranked by the rule": (ranked & usd.notna()).sum(axis=1)}
for lo in (20e6, 10e6, 5e6, 2e6):
    a = (med >= lo) & old & ~ranked
    out[f"never ranked, {lo/1e6:.0f}m"] = a.sum(axis=1)
    out[f"nor in the sister's 60, {lo/1e6:.0f}m"] = (a & ~sister).sum(axis=1)
x = pd.DataFrame(out).loc["2022-01-01":]
print(x.groupby(x.index.to_period("Q")).median().astype(int).to_string())
print("days with 20:\n", (x.groupby(x.index.year).agg(lambda s: (s >= 20).mean())).round(2).to_string())

# scatter to 31 December 2024 only: deviation of a coin's daily change less the day's mean; no mean is printed


from scipy.stats import norm  # noqa: E402

c = pd.read_csv(STORE / "crypto_base/dev/coins.csv").query("market == 'um'").reset_index(drop=True)
grid = pd.date_range("2020-01-01", "2024-12-31")
cl = np.asarray(np.load(STORE / "crypto_base/dev/um_60/close.npy", mmap_mode="r")[:, 23::24]).T
P = pd.DataFrame(cl, index=grid, columns=c.symbol)
r = P.pct_change(fill_method=None)
r.columns = [canon("binance", s, "2024-06-01") for s in P.columns]
r = r.T.groupby(level=0).first().T
sets = {"ranked": ranked & usd.notna(), "never ranked nor sister, 5m": (med >= 5e6) & old & ~ranked & ~sister}
for k, a in sets.items():
    a = a.reindex(index=grid, columns=r.columns, fill_value=False).shift(1, fill_value=False).loc["2022-01-01":]
    x = r.loc["2022-01-01":].where(a)
    e = x.sub(x.mean(axis=1), axis=0)
    s = float(np.sqrt(np.nanmean(e.to_numpy() ** 2)))
    print(k, "| deviation of a coin a day", round(s, 4), "| coin-days", int(e.notna().sum().sum()))
    for N, T, what in ((100, 692, "2025 and 2026"), (100, 1781, "2022 to 2026"), (130, 692, "2025 and 2026"), (130, 1781, "2022 to 2026")):
        swing = .99 * s * np.sqrt(365 / (.4 * N))
        print(f"   {N} coins, {what}: swing {swing:.0%}; chance at 22, 15, 7.5% a year", [round(100 * norm.cdf(m / (swing * np.sqrt(365 / T)) - 1.645)) for m in (.22, .15, .075)])
