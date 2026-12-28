# ruff: noqa: E501
"""models-r02, the skeptic on the result, B, C, D, E: the rest beyond the failed book, the safe form closing by closing,
what carries the money, the forms that look better.

    python scripts/research_center.py run -- python .../r02_result_money.py <scratch folder of r02_result_build.py>
"""
import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "week_rank"))
import wr_engine as we  # noqa: E402
import wr_figures as wf  # noqa: E402
import wr_settings  # noqa: E402,F401
from bench import stats  # noqa: E402
from tests_crypto_models.search import correlation  # noqa: E402

W = Path(sys.argv[1])
A, Z, N = "2022-01-08", "2024-12-31", 10_000


def got(name):
    with (W / f"{name}.pkl").open("rb") as f:
        return pickle.load(f)


def draws(n, block=4, seed=5):
    r = np.random.default_rng(seed)
    a = r.integers(0, n, (N, -(-n // block)))
    return ((a[:, :, None] + np.arange(block)).reshape(N, -1)[:, :n]) % n


def sh(x):
    return x.mean(-1) / x.std(-1, ddof=1) * 365**.5


nets = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "nl_results/center/ml_coin_week_rank/all_forms.parquet").loc[A:Z]
two, mean = got("two_books"), got("mean_coin")
print("================ B")
t = pd.concat([nets[["main", "rest book", "known part"]], two[["neutral", "trend"]], mean.rename("mean")], axis=1).dropna()
w = wf.weeks(t)
print("a year:", (w.mean() * 365 / 7).round(3).to_dict(), "Sharpe daily", {c: round(float(sh(t[c].to_numpy())), 2) for c in t})
print("weekly correlations\n", w.corr().round(2).to_string())


def reg(y, xs):
    g = stats.newey_west_alpha(w[y], w[xs], 4, 365 / 7)
    print(f"{y} on {xs}: constant {g['alpha_ann']:.3f} t {g['t_alpha']:.2f} slopes {({k: round(v, 2) for k, v in g['betas'].items()})} r2 {g['r2']:.2f}")


reg("main", ["neutral", "trend", "mean"])
reg("main", ["known part"])
reg("main", ["known part", "trend", "mean"])
reg("main", ["known part", "neutral", "trend", "mean"])
reg("rest book", ["neutral", "trend", "mean"])
reg("rest book", ["known part"])
reg("main", ["rest book", "known part"])
i = draws(len(w))
m, r_, k_ = (w[c].to_numpy()[i].mean(1) * 365 / 7 for c in ("main", "rest book", "known part"))
q = r_ / m
print("rest / main: 95%", np.quantile(q, [.025, .5, .975]).round(2), "share of draws at half or more", np.mean(q >= .5).round(2), "; rest a year 95%", np.quantile(r_, [.025, .975]).round(3), "p rest <= 0", np.mean(r_ <= 0).round(3),
      "; main less rest", np.quantile(m - r_, [.025, .5, .975]).round(3), "; main less known", np.quantile(m - k_, [.025, .5, .975]).round(3), np.mean(m <= k_).round(3))
s, e8 = got("steps"), got("eight")
st4 = s["step4"]
y = np.asarray(s["times"].year)
for name, x in (("main", s["final"]), ("rest", e8["rest"]), ("known", e8["known"])):
    c = correlation(x, s["eb"], st4)
    print("rank correlation", name, {v: round(float(np.nanmean(c[y == v])), 3) for v in (2022, 2023, 2024)}, "all", round(float(np.nanmean(c)), 3))
c1 = {n: round(float(np.nanmean(correlation(s["final"], x, st4))), 2) for n, x in zip(e8["names"], e8["ranked"], strict=True)}
print("main score with each of the eight", c1, " with known", round(float(np.nanmean(correlation(s["final"], e8["known"], st4))), 2), "with rest", round(float(np.nanmean(correlation(s["final"], e8["rest"], st4))), 2))
books = {n: got(n) for n in ("main", "safe", "cap", "forced", "rest", "known")}
fr = {n: b.frame().loc[A:Z] for n, b in books.items()}
print(pd.DataFrame({n: {"price": f.price.mean() * 365, "funding": f.funding.mean() * 365, "cost": f.cost.mean() * 365, "net": f.net.mean() * 365} | {v: f.net[f.index.year == v].mean() * 365 for v in (2022, 2023, 2024)} for n, f in fr.items()}).round(3).to_string())

print("================ C")
mk = got("market")
main = books["main"]
g_main = we.gains_of_deals(mk, main.deals)
dm = main.deals.assign(price=g_main["price"], fund=g_main["funding"])
E = pd.Series(main.money)
total = (nets["main"].mean() - nets[["safe form", "cap alone", "forced closing alone"]].mean()) * 365
print("points a year lost against main:", total.round(3).to_dict())
yr = 365 / 1089
for name in ("forced", "safe"):
    b = books[name]
    d = b.deals.assign(**we.gains_of_deals(mk, b.deals).rename(columns={"funding": "fund"}))
    e = pd.Series(b.money)
    old = {(k, c): not also for k, c, _, also in b.forced}
    f = d[d.why == "forced"].copy()
    f["old"] = [old[k, c] for k, c in zip(f["exit"], f["coin"], strict=True)]
    # what the same units would have made from the closing to the end that the main form gave this piece
    key = dm.set_index(["part", "coin"])
    j = f.set_index(["part", "coin"]).join(key[["exit", "exit_price"]], rsuffix="_m")
    rate = np.vstack([np.zeros((1, mk.mark.shape[1])), np.cumsum(np.nan_to_num(mk.mark).astype(float) * np.nan_to_num(mk.funding), axis=0)])
    co = j.index.get_level_values("coin").to_numpy(int)
    money = e.reindex(j.index.get_level_values("part")).to_numpy() * 42
    u = j["units"].to_numpy()
    fwd = u * (j["exit_price_m"] - j["exit_price"]).to_numpy() - u * (rate[j["exit_m"].to_numpy(int), co] - rate[j["exit"].to_numpy(int), co])
    close = mk.mark[j["exit"].to_numpy(int), co].astype(float)
    at_once = u * (close - j["exit_price"].to_numpy())
    j["given_up"], j["at_once"] = fwd / money * yr, at_once / money * yr
    j["short"] = u < 0
    print(name, "closings", len(b.forced), "old", sum(old.values()), "; pieces", len(j), "; points a year given up by closing:", round(j["given_up"].sum(), 3))
    print(j.groupby(["old", "short"])[["given_up", "at_once"]].agg(["sum", "size"]).round(3).to_string())
    k, c = np.array([[x[0], x[1]] for x in b.forced]).T
    yr_ = pd.Series(mk.times[k].year).value_counts().sort_index().to_dict()
    ev = j.reset_index().groupby(["exit", "coin"]).agg(short=("short", "first"), level=("exit_price", "first"), gone=("given_up", "sum"), old=("old", "first")).reset_index()
    cl = mk.mark[ev["exit"], ev["coin"]].astype(float)
    entry = ev["level"] / np.where(ev["short"], 1.4, .6)
    back = np.where(ev["short"], cl < 1.36 * entry, cl > .64 * entry)
    print("   by year", yr_, "short closings", int(ev["short"].sum()), "of", len(ev), "; the hour closed back inside the 36%:", round(back.mean(), 2), "; given up on those", round(ev["gone"][back].sum(), 3))
    print("   ten closings that gave up most:", ev.nlargest(10, "gone")["gone"].sum().round(3), "; share of closings that saved money", round((ev["gone"] < 0).mean(), 2))
    dr = set(zip(dm.part, dm.coin, strict=True)) - set(zip(d.part, d.coin, strict=True))
    x = dm.set_index(["part", "coin"]).loc[list(dr)]
    x = (x["price"] + x["fund"]) / (E.reindex(x.index.get_level_values("part")).to_numpy() * 42) * yr
    print("   pieces of the main form never entered here:", len(x), "they made", round(x.sum(), 3), "points a year there")
print("exposure of main", round(fr["main"].exposure.mean(), 2), "largest", round(fr["main"].exposure.max(), 2), "; largest net short in main", round(fr["main"].short.max(), 3), "worst day of main", round(nets["main"].min(), 3))

print("================ D")
b = main
on = (b.days >= A) & (b.days <= Z)
e = b.equity[:-1][on, None]
pr, fu, co = b.price[on] / e[:, None], b.funding[on] / e[:, None], b.cost[on] / e
print("a year, long parts and short parts: price", (pr.sum((0, 2)) * yr).round(3), "funding", (fu.sum((0, 2)) * yr).round(3), "cost together", round(co.sum() * yr, 3))
idx = nets.index
for v in (2022, 2023, 2024):
    kk = idx.year == v
    f_ = 365 / kk.sum()
    print("  ", v, "price long, short", (pr[kk].sum((0, 2)) * f_).round(3), "funding long, short", (fu[kk].sum((0, 2)) * f_).round(3), "net", round(nets["main"][kk].mean() * 365, 3), "mean coin", round(mean.reindex(idx)[kk].mean() * 365, 3))
net_c = b.by_coin()[on]
asset = np.array([n.split("/")[1] if "/" in n else n for n in b.names])
coin = pd.Series(net_c.sum(0) * yr, asset).groupby(level=0).sum()
coin = coin[coin != 0].sort_values(ascending=False)
print("coins held", len(coin), "above zero", int((coin > 0).sum()), "; best ten", coin.head(10).round(3).to_dict(), "sum", round(coin.head(10).sum(), 3), "; worst ten sum", round(coin.tail(10).sum(), 3), coin.tail(5).round(3).to_dict())
fc = pd.Series(fu.sum((0, 1)) * yr, asset).groupby(level=0).sum().sort_values(ascending=False)
print("funding by coin", fc.head(10).round(4).to_dict(), "ten best", round(fc.head(10).sum(), 3), "of", round(fc.sum(), 3))
fd = pd.Series(fu.sum((1, 2)), idx).sort_values(ascending=False)
print("funding: ten best days", round(fd.head(10).sum() * yr, 3), fd.head(6).round(4).to_dict())
rate, mark = np.nan_to_num(mk.funding).astype(float), np.nan_to_num(mk.mark).astype(float)
held = np.abs(rate[rate != 0])
# every stamp of every piece: money by size of the rate
d = dm
pay = {}
for lo, hi in ((0, 1e-4), (1e-4, 5e-4), (5e-4, 2e-3), (2e-3, 1e-2), (1e-2, 1)):
    q = np.where((np.abs(rate) > lo) & (np.abs(rate) <= hi), rate, 0)
    cum = np.vstack([np.zeros((1, q.shape[1])), np.cumsum(mark * q, axis=0)])
    x = -d.units.to_numpy() * (cum[d.exit.to_numpy(int), d.coin.to_numpy(int)] - cum[d.entry.to_numpy(int), d.coin.to_numpy(int)])
    x = x / (E.reindex(d.part).to_numpy() * 42) * yr
    pay[f"{lo:.2%} to {hi:.2%}"] = (round(x[d.units > 0].sum(), 3), round(x[d.units < 0].sum(), 3))
print("funding by size of a single rate, long parts and short parts", pay)
fd_piece = (d.fund / (E.reindex(d.part).to_numpy() * 42) * yr).to_numpy()
pp = (d.price / (E.reindex(d.part).to_numpy() * 42) * yr).to_numpy()
own = d.fund.to_numpy() / (np.abs(d.units) * d.entry_price).to_numpy()
for lo, hi in ((-9, -.01), (-.01, 0), (0, .01), (.01, .03), (.03, 9)):
    k = (own > lo) & (own <= hi)
    print(f"   pieces with funding of {lo:.0%} to {hi:.0%} of their size in the week: {k.mean():.1%} of pieces, funding {fd_piece[k].sum():+.3f}, price {pp[k].sum():+.3f}")
best = nets["main"].nlargest(10)
print("ten best days", best.round(3).to_dict(), "share", round(best.sum() / nets["main"].sum(), 2), "; ten worst sum", round(nets["main"].nsmallest(10).sum(), 3), "best sum", round(best.sum(), 3))
for day in best.index[:10]:
    x = pd.Series(net_c[idx.get_loc(day)], asset).sort_values()
    print("  ", day.date(), x.tail(3).round(3).to_dict(), "mean coin", round(float(mean.get(day, np.nan)), 3))
x = nets["main"]
print("skew", round(x.skew(), 2), "; without ten best and ten worst days a year", round(x.sort_values().iloc[10:-10].mean() * 365, 3))
wk = w["mean"]
grp = pd.qcut(wk, 5, labels=["falls most", "2", "3", "4", "rises most"])
print("main by weather (weeks sorted by the mean coin), a year", (w["main"].groupby(grp, observed=True).mean() * 365 / 7).round(2).to_dict())
vol = mean.rolling(28).std().shift(1).reindex(idx)
print("main by past 28-day volatility of the mean coin, thirds", (x.groupby(pd.qcut(vol, 3, labels=["calm", "middle", "wild"]), observed=True).mean() * 365).round(2).to_dict())
half = x.index < "2023-07-06"
roll = (1 + x).cumprod()
print("first half", round(x[half].mean() * 365, 3), "second half", round(x[~half].mean() * 365, 3), "; Sharpe", round(float(sh(x[half].to_numpy())), 2), round(float(sh(x[~half].to_numpy())), 2))
print("mean against middle: what a fifth does in seven days, less beta (all decisions of the six hours, bp)")
from crypto_base import readings as rd  # noqa: E402

grpd = rd.tiles(np.where(st4, s["final"], np.nan), st4)
raw = s["f"]
row = {}
for k in range(5):
    z = np.where((grpd == k) & np.isfinite(s["eb"]), s["eb"], np.nan)
    row[k] = (np.nanmean(np.nanmean(z, 1)) * 1e4, np.nanmean(np.nanmedian(z, 1)) * 1e4)
print({("worst", "2", "3", "4", "best")[k]: tuple(np.round(v, 0)) for k, v in row.items()}, "(mean, middle coin); best less worst", round(row[4][0] - row[0][0]), round(row[4][1] - row[0][1]))

print("================ E: the forms that look better")
wn = nets.dropna()
key = wn.index.normalize() - pd.to_timedelta(wn.index.day_of_week, "D")
full = (pd.Series(key, wn.index).groupby(key).transform("size") == 7).to_numpy()
x = {c: wn[c].to_numpy()[full].reshape(-1, 7) for c in wn}
i = draws(len(x["main"]))
bm = sh(x["main"][i].reshape(N, -1))
for c in ("60 largest", "monthly fits", "cap alone", "rest book", "known part", "trees alone", "safe form"):
    v = sh(x[c][i].reshape(N, -1)) - bm
    print(f"   {c} less main: {sh(nets[c].to_numpy()) - sh(nets['main'].to_numpy()):+.2f}, error {v.std():.2f}, share above zero {np.mean(v > 0):.2f}")
four = np.isin(asset, ["TRB", "LOOM", "UNFI", "BLZ"])
autumn = (idx >= "2023-09-01") & (idx <= "2023-10-31")
print("funding of TRB, LOOM, UNFI, BLZ", round(fu[:, :, four].sum() * yr, 3), "of it September and October 2023", round(fu[autumn][:, :, four].sum() * yr, 3), "; all coins in these two months", round(fu[autumn].sum() * yr, 3))
