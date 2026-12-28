# ruff: noqa: E501
"""models-r02, the skeptic on the result: are the prices and the funding behind the largest gains real? The one day of June 2022,
the 4% between trigger and loss in the safe form, chance errors of the hurdles that were missed.

    python scripts/research_center.py run -- python .../r02_result_prices.py <scratch folder of r02_result_build.py>
"""
import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "week_rank"))
import wr_figures as wf  # noqa: E402
import wr_inputs as wi  # noqa: E402
import wr_settings as st  # noqa: E402
from crypto_base import tables  # noqa: E402

W = Path(sys.argv[1])
A, Z, N = "2022-01-08", "2024-12-31", 10_000


def got(name):
    with (W / f"{name}.pkl").open("rb") as f:
        return pickle.load(f)


b, mk = got("main"), got("market")
nets = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "nl_results/center/ml_coin_week_rank/all_forms.parquet").loc[A:Z]
on = (b.days >= A) & (b.days <= Z)
days = b.days[on]
e = b.equity[:-1][on, None]
price = b.price[on].sum(1) / e
um, spot = wi.coins("um"), wi.coins("spot")
ts = tables.grid("spot", 60)
sclose = wi.table("spot", "close")
strade = wi.table("spot", "trades")
print("== the 40 largest coin-days by size of the gain or loss: the perpetual against the coin's spot price, 00:00 to 00:00")
flat = np.argsort(-np.abs(price).ravel())[:40]
bad, rows = 0, []
for q in flat:
    i, c = np.unravel_index(q, price.shape)
    a = mk.times.get_loc(days[i])
    p = mk.mark[a + 24, c] / mk.mark[a, c] - 1
    x = [np.nan]
    for k in np.flatnonzero((spot["asset"] == um["asset"][c]).to_numpy()):
        j = ts.get_loc(days[i])
        if strade[k, j] > 0 and strade[k, j + 24] > 0:
            x.append(sclose[k, j + 24] / sclose[k, j] - 1)
    x = np.array(x)
    near = x[np.nanargmin(np.abs(x - p))] if np.isfinite(x).any() else np.nan
    rows.append((days[i].date(), um["coin"][c], round(price[i, c], 3), round(float(p), 3), round(float(near), 3)))
t = pd.DataFrame(rows, columns=["day", "perpetual", "gain on equity", "perpetual moved", "spot moved"])
t["apart"] = (t["perpetual moved"] - t["spot moved"]).abs()
print(t.head(12).to_string(), "\n without a spot price:", int(t["spot moved"].isna().sum()), "; largest distance", t["apart"].max(), "; above 0.05:", t[t.apart > .05].to_string())

print("== UNFI, June 2022")
c = b.names.index("UNFIUSDT/UNFI/0") if "UNFIUSDT/UNFI/0" in b.names else next(i for i, n in enumerate(b.names) if "/UNFI/" in n)
for d in pd.date_range("2022-06-04", "2022-06-12"):
    i, a = days.get_loc(d), mk.times.get_loc(d)
    k = np.flatnonzero((spot["asset"] == "UNFI").to_numpy())[0]
    j = ts.get_loc(d)
    print(d.date(), "book", round(nets["main"].iloc[i], 3), "UNFI", round(price[i, c], 3), "perpetual at the start", round(float(mk.mark[a, c]), 3), "spot", round(float(sclose[k, j]), 3), "high", round(float(np.nanmax(mk.high[a + 1:a + 25, c])), 2),
          "exposure of the day in UNFI", round(float(b.gross[on][i]), 2), "funding", round(float(np.nansum(mk.funding[a + 1:a + 25, c])), 4))
x = pd.Series(price[:, c], days)
print("UNFI by year", (x.groupby(x.index.year).sum()).round(3).to_dict(), "7 June alone", round(x["2022-06-07"], 3), "4 to 12 June", round(x["2022-06-04":"2022-06-12"].sum(), 3))
n = nets["main"]
for what, k in (("7 June 2022", ["2022-06-07"]), ("4 to 12 June 2022", pd.date_range("2022-06-04", "2022-06-12"))):
    y = n.drop(pd.DatetimeIndex(k))
    print("without", what, "return", round(y.mean() * 365, 3), "Sharpe", round(wf.sharpe(y), 2), "2022 alone", round(y[y.index.year == 2022].mean() * 365, 3))
for name in ("cap alone", "safe form", "forced closing alone", "60 largest", "monthly fits", "rest book", "known part", "trees alone", "B", "C daily", "D daily"):
    print("   7 June 2022 in", name, round(nets.loc["2022-06-07", name], 3), end=";")

print("\n== funding rates of the table, 2022 to 2024")
r = mk.funding[np.nan_to_num(mk.funding) != 0]
print("stamps", len(r), "smallest", r.min(), "largest", r.max(), "share beyond 1%", np.mean(np.abs(r) > .01), "beyond 3%", int((np.abs(r) > .0301).sum()))
g = b.funding[on].sum(1) / e
q = np.argsort(-g.ravel())[:12]
for z in q:
    i, c_ = np.unravel_index(z, g.shape)
    a = mk.times.get_loc(days[i])
    f = mk.funding[a + 1:a + 25, c_]
    print("  ", days[i].date(), um["coin"][c_], "received", round(g[i, c_], 4), "price", round(price[i, c_], 4), "rates", np.round(f[np.nan_to_num(f) != 0], 4))

print("== safe form: what lies between 36% (trigger) and 40% (loss)")
for name in ("safe", "forced"):
    s = got(name)
    at = [(s.days <= (mk.times[x[0]] - wi.HOUR)).sum() for x in s.forced]
    lost = np.array([x[2] / s.equity[k] for x, k in zip(s.forced, at, strict=True)])
    old = np.array([not x[3] for x in s.forced])
    print(name, "value closed over equity, mean", round((lost / .4).mean(), 4), "; 4% of it, points a year", round((lost * .1).sum() * 365 / 1089, 3), "of which old entry price", round((lost[old] * .1).sum() * 365 / 1089, 3))
    # how far the entry price of the closed position lies from the price of the last new part is not kept; count repeats
    k = pd.Series([x[1] for x in s.forced]).value_counts()
    print("   coins closed", len(k), "closed five times or more", int((k >= 5).sum()), "their closings", int(k[k >= 5].sum()), {b.names[i].split("/")[1]: int(v) for i, v in k.head(8).items()})

print("== chance errors, whole weeks in blocks of four")
key = nets.index.normalize() - pd.to_timedelta(nets.index.day_of_week, "D")
full = (pd.Series(key, nets.index).groupby(key).transform("size") == 7).to_numpy()


def boot(x, f):
    i = np.random.default_rng(5).integers(0, len(x), (N, -(-len(x) // 4)))
    i = (i[:, :, None] + np.arange(4)).reshape(N, -1)[:, :len(x)] % len(x)
    v = f(x[i].reshape(N, -1))
    return v


ret = lambda v: v.mean(1) * 365  # noqa: E731
shp = lambda v: v.mean(1) / v.std(1, ddof=1) * 365**.5  # noqa: E731
a = nets["safe form"].to_numpy()[full].reshape(-1, 7)
v = boot(a, ret)
print("safe form, return a year: error", v.std().round(3), "share of draws at 15% or more", np.mean(v >= .15).round(2))
y = nets.loc["2024", "main"]
k = y.index.normalize() - pd.to_timedelta(y.index.day_of_week, "D")
y = y[(pd.Series(k, y.index).groupby(k).transform("size") == 7).to_numpy()].to_numpy().reshape(-1, 7)
v = boot(y, shp)
print("2024 alone, Sharpe ratio: error", v.std().round(2), "share at 0.8 or more", np.mean(v >= .8).round(2))
y = nets["rest book"]
for q in (2022, 2023, 2024):
    print("  rest book", q, round(wf.sharpe(y[y.index.year == q]), 2), end=";")
v = boot(nets["rest book"].to_numpy()[full].reshape(-1, 7), shp)
print("rest book Sharpe error", v.std().round(2), "share at 0.8 or more", np.mean(v >= .8).round(2))

print("== money against ranks: B and E, common coins at 00:00 (bp in seven days, less beta)")
s, z = got("steps"), got("sister")
from crypto_base import readings as rd  # noqa: E402

d = s["times"].hour == 0
com = z["common"]
eb = rd.eb(s["f"], com, s["beta"])
for name, x in (("ours", s["final"]), ("her trees", z["score_e"])):
    g = rd.tiles(np.where(com, x, np.nan), com)
    m = {k: np.where((g == k) & np.isfinite(eb), eb, np.nan)[d] for k in range(5)}
    me = [np.nanmean(np.nanmean(m[k], 1)) * 1e4 for k in range(5)]
    mi = [np.nanmean(np.nanmedian(m[k], 1)) * 1e4 for k in range(5)]
    print(name, "mean of fifths", np.round(me), "middle coin", np.round(mi), "best less worst", round(me[4] - me[0]), round(mi[4] - mi[0]))
    pear = [np.corrcoef(np.nan_to_num(x[i][k]), eb[i][k])[0, 1] for i in np.flatnonzero(d) if (k := com[i] & np.isfinite(eb[i]) & np.isfinite(x[i])).sum() > 10]
    print("   ordinary correlation of the score with the return itself", round(float(np.nanmean(pear)), 4))
st.refuse_late(mk.times[-1:], "market")
