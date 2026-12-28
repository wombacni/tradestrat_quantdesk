# ruff: noqa: E501
"""models-r02, the skeptic on the result, A: C against D, the rank test of hurdle 9.3, the gap of 9.2, signs of a leak.

    python scripts/research_center.py run -- python .../r02_result_ladder.py <scratch folder of r02_result_build.py>
"""
import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "week_rank"))
import wr_figures as wf  # noqa: E402
import wr_settings  # noqa: E402,F401
from crypto_base import readings as rd  # noqa: E402
from tests_crypto_models.search import correlation  # noqa: E402

W = Path(sys.argv[1])
N = 10_000


def got(name):
    with (W / f"{name}.pkl").open("rb") as f:
        return pickle.load(f)


def draws(n, block=4, seed=5):
    r = np.random.default_rng(seed)
    a = r.integers(0, n, (N, -(-n // block)))
    return ((a[:, :, None] + np.arange(block)).reshape(N, -1)[:, :n]) % n


def sh(x):
    return x.mean(-1) / x.std(-1, ddof=1) * 365**.5


def pair(a, b, what):
    """Sharpe ratio of a less that of b (each a list of daily series, their ratios averaged), whole weeks in blocks of four."""
    t = pd.concat([*a, *b], axis=1, keys=range(len(a) + len(b))).dropna()
    k = t.index.normalize() - pd.to_timedelta(t.index.day_of_week, "D")
    full = pd.Series(k, t.index).groupby(k).transform("size") == 7
    x = t[full.to_numpy()].to_numpy().reshape(-1, 7, t.shape[1])
    i = draws(len(x))
    ratio = np.stack([sh(x[i, :, c].reshape(N, -1)) for c in range(x.shape[2])], 1)
    d = ratio[:, :len(a)].mean(1) - ratio[:, len(a):].mean(1)
    m = np.array([sh(t.iloc[:, c].to_numpy()) for c in range(t.shape[1])])
    print(f"{what}: {m[:len(a)].mean() - m[len(a):].mean():+.2f}, error {d.std():.2f}, 95% {np.quantile(d, .025):+.2f} to {np.quantile(d, .975):+.2f}, "
          f"share <= 0 {np.mean(d <= 0):.3f}, share > 0.5 {np.mean(d > .5):.2f}; corr of first and last series {t.iloc[:, 0].corr(t.iloc[:, -1]):.2f}")


def test(a, b=None):
    """Mean of a daily series of rank correlations and its error, whole weeks in blocks of four."""
    x = a if b is None else a - b
    w = wf.weeks(x.dropna(), "mean").to_numpy()
    d = w[draws(len(w))].mean(1)
    return w.mean(), d.std(), np.mean(d <= 0)


s, z = got("steps"), got("sister")
nets = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "nl_results/center/ml_coin_week_rank/all_forms.parquet")
a, e = "2022-01-08", "2024-12-29"
n = nets.loc[a:e]
print("== the rebuilt pieces are those of the run:", {k: float(np.abs(got(p).frame()["net"].loc[a:e] - n[c]).max()) for k, p, c in (("main", "main", "main"), ("safe", "safe", "safe form"), ("rest", "rest", "rest book"))})
print("== C less D")
pair([n["C daily"], n["C half way"]], [n["D daily"], n["D half way"]], "after costs, mean of daily and half way")
w = z["weights"]
parts = {(k, r): w[k, r].loc[a:e] for k in "CD" for r in ("daily", "half way")}
for what, f in (("before costs", lambda x: x.price + x.funding), ("price alone", lambda x: x.price)):
    pair([f(parts["C", r]) for r in ("daily", "half way")], [f(parts["D", r]) for r in ("daily", "half way")], what)
print(pd.DataFrame({f"{k} {r}": {"net": x.net.mean() * 365, "price": x.price.mean() * 365, "funding": x.funding.mean() * 365, "cost": x.cost.mean() * 365, "vol": x.net.std() * 365**.5,
                                "price ratio": sh(x.price.to_numpy())} for (k, r), x in parts.items()}).round(3).to_string())
for y in (2022, 2023, 2024):
    print(y, {f"{k} {r}": round(float(sh(x.net[x.index.year == y].to_numpy())), 2) for (k, r), x in parts.items()})

print("== rank correlations on the common coins, 00:00")
d = np.flatnonzero(s["times"].hour == 0)
t = s["times"][d]
com = z["common"]
ours, hers = s["mix"], z["hers"]
f = s["f"]
eb = rd.eb(f, com, s["beta"])
vol = s["vol"]


def ic(x, y, use=com):
    return pd.Series(correlation(x[d], y[d], use[d]), t).loc[a:]


ours3, hers3 = s["final"], z["score_e"]
for name, x, y in (("as tested: mix and her trees, 7 days net of beta", ours, hers), ("after step 3 (volatility and beta taken out), the scores of B and E", ours3, hers3)):
    p, q = ic(x, eb), ic(y, eb)
    m, se, pr = test(p, q)
    print(f"{name}: ours {p.mean():.4f}, hers {q.mean():.4f}, difference {m:+.4f}, error {se:.4f}, share <= 0 {pr:.3f}")
    print("   by year, ours, hers:", {y_: (round(p[p.index.year == y_].mean(), 3), round(q[q.index.year == y_].mean(), 3)) for y_ in (2022, 2023, 2024)})
print("calm alone (minus own volatility) with the next 7 days net of beta:", round(ic(-vol, eb).mean(), 4), " agreement with calm: ours", round(ic(ours, -vol).mean(), 3), "hers", round(ic(hers, -vol).mean(), 3),
      " ours with hers", round(ic(ours, hers).mean(), 3), " after step 3", round(ic(ours3, hers3).mean(), 3))
# her weights: what they rank, and money against ranks
W_ = {k: wsx for k, wsx in ((k, w[k]) for k in "CD")}
r = z["returns"]
m_ = pd.Series(0, r.index)
idx = W_["C"].index
print("== the weights of her construction against what follows (ranks; and money for a dollar)")
R = {h: sum(r.shift(-i) for i in range(h)).reindex(idx) for h in (1, 3, 5, 7)}
for h, y in R.items():
    row = []
    for k in "CD":
        x = W_[k]
        c = pd.Series(correlation(x.to_numpy(), y.to_numpy(), (x != 0).to_numpy()), idx).loc[a:e]
        row.append(c)
    g = [(W_[k] * y.fillna(0)).sum(axis=1).loc[a:e] / h * 1e4 for k in "CD"]
    print(f"   next {h} days: rank correlation C {row[0].mean():.4f} D {row[1].mean():.4f} difference {test(row[0], row[1])[0]:+.4f} error {test(row[0], row[1])[1]:.4f}; price bp a day C {g[0].mean():.1f} D {g[1].mean():.1f}")
for k in "CD":
    x = W_[k].loc[a:e]
    v = z["trees"]["vol"].reindex(x.index)
    print("  ", k, "names", round((x != 0).sum(1).mean(), 1), "effective names", round((1 / (x**2).sum(1)).mean(), 1), "largest", round(x.abs().max(1).mean(), 3), "corr of |w| with vol", round(pd.Series(correlation(x.abs().to_numpy(), v.to_numpy(), (x != 0).to_numpy())).mean(), 2))

print("== signs of a leak: rank correlation of the final score, coins of step 4, all six hours")
fin, st4 = s["final"], s["step4"]
al = pd.Series(correlation(fin, s["eb"], st4), s["times"])
age = al.groupby([al.index.year, al.index.month]).mean().unstack(0)
print(age.round(3).T.to_string())
jan = al[(al.index.month == 1) & (al.index.day <= 7)]
print("first seven days after each fit:", jan.groupby(jan.index.year).mean().round(3).to_dict())

print("== the gap of 9.2")
u = got("unfilled")
b = u["book"]
d0 = d
fu = u["f"]


def mo(x, k):
    ok = k & np.isfinite(x)
    return np.where(ok, x, 0).sum(1) / np.maximum(ok.sum(1), 1)


want = mo(fu, u["top"])[d0] - mo(fu, u["low"])[d0]
gain = u["gains"].sum(axis=1).groupby(b.deals["part"]).sum()
val = (gain / pd.Series(b.money)).reindex(range(len(d0)))
openp = set(b.deals.loc[b.deals["why"] == "open", "part"])
ok = np.isfinite(want) & val.notna().to_numpy() & ~val.index.isin(openp)
gap = pd.Series(np.where(ok, (val.to_numpy() - want) * 1e4 / 7, np.nan), s["times"][d0])
print("mean", gap.mean(), "parts", int(ok.sum()), "size", gap.abs().mean())
big = gap.abs().sort_values(ascending=False).head(12).index
print(gap[big].round(1).to_string())
hole = ((gap.index >= "2022-02-18") & (gap.index <= "2022-03-01")) | ((gap.index >= "2022-03-25") & (gap.index <= "2022-04-03"))
print("parts that touch the holes:", int(hole.sum()), "their share of the mean gap (bp a day):", round(gap[hole].sum() / gap.notna().sum(), 3), "the others alone:", round(gap[~hole].mean(), 3), "largest of the others", round(gap[~hole].abs().max(), 1))
# funding: sum of rates against units times price times rate
g = u["gains"]
E = pd.Series(b.money).reindex(b.deals["part"]).to_numpy()
fsum = pd.Series(g["funding"].to_numpy() / E).groupby(b.deals["part"].to_numpy()).sum()
psum = pd.Series(g["price"].to_numpy() / E).groupby(b.deals["part"].to_numpy()).sum()
mk = got("market")
cum = np.vstack([np.zeros((1, mk.funding.shape[1])), np.cumsum(mk.funding.astype(float), axis=0)])
dl = b.deals
c, i, j = (dl[k].to_numpy(int) for k in ("coin", "entry", "exit"))
flat = -(np.sign(dl["units"]) * np.abs(dl["units"] * dl["entry_price"]) / E * (cum[j, c] - cum[i, c]))
fl = pd.Series(np.asarray(flat)).groupby(dl["part"].to_numpy()).sum()
dif = ((fsum - fl) * 1e4 / 7).reindex(range(len(d0)))
dif.index = s["times"][d0]
print("of it from funding at the price of the stamp instead of the fill price:", round(dif[ok].mean(), 3), "bp a day; largest", round(dif[ok].abs().max(), 1))
left = gap - dif
print("the rest of the gap: mean", round(left.mean(), 3), "largest", round(left.abs().max(), 1), left.abs().sort_values(ascending=False).head(5).round(1).to_dict())
sw = pd.DataFrame({"gap": gap, "funding": dif})
top1 = big[0]
q = int(np.flatnonzero(gap.index == top1)[0])
x = dl[dl["part"] == q].assign(gain=g[dl["part"] == q].sum(axis=1) / b.money[q])
x["name"] = [b.names[k] for k in x["coin"]]
x["fsum"] = np.asarray(flat)[dl["part"] == q]
x["fund"] = (g["funding"] / E)[dl["part"] == q]
print(sw.loc[big].round(1).to_string())
print(top1, x.sort_values("gain").iloc[[0, 1, 2, -3, -2, -1]][["name", "units", "entry_price", "exit_price", "why", "gain", "fund", "fsum"]].to_string())
print("== the parts whose gap is not funding: what the engine made of a coin against its published outcome")
for day in ("2022-04-01", "2022-06-10", "2022-06-11"):
    q = int(np.flatnonzero(gap.index == day)[0])
    x = dl[dl["part"] == q]
    gain_ = pd.Series((g[dl["part"] == q].sum(axis=1) / (np.abs(x["units"]) * x["entry_price"])).to_numpy(), x["coin"].to_numpy(int)).groupby(level=0).sum()
    for side, sign in (("top", 1), ("low", -1)):
        for j in np.flatnonzero(u[side][d0[q]]):
            k = u["pick"][d0[q], j]
            own_, pub = gain_.get(k, np.nan), sign * fu[d0[q], j]
            if not abs(own_ - pub) < .03:
                print("  ", day, side, b.names[k], "engine", round(float(own_), 3), "published", round(float(pub), 3), x.loc[x["coin"] == k, "why"].tolist(), "entry, exit row", x.loc[x["coin"] == k, ["entry", "exit"]].to_numpy().tolist())
