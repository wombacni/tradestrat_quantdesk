# ruff: noqa: E501
"""Skeptic of models-r02, attack on the plan ml_coin_week_rank: COUNTS ONLY.

No return, spread or rank correlation with later returns of the ranking is computed. Moves of 45% are counted over ALL coins of
step 4, never by fifth. The positions are used for sizes (names a side, cap, margins, both sides at once), at entry weights.
Volatility: 720 hourly spot log returns. Beta: 60 days of 4-hour returns, wd.slopes, eligibility read off the stored rows.
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [str(ROOT / "scripts/nl"), str(ROOT)]
from crypto_base import readings as rd  # noqa: E402
from crypto_base import world as wd  # noqa: E402
from tests_crypto_models import evaluate as ev  # noqa: E402
from tests_crypto_models.features import ranks  # noqa: E402

S = Path(os.environ["QUANTDESK_STORE"]) / "nl_results"
B = S / "crypto_base/dev"
OUT = Path(sys.argv[1])


def table(market, name):
    return np.load(B / f"{market}_60/{name}.npy", mmap_mode="r")


f = np.load(S / "crypto_models/run/forecasts.npz", allow_pickle=True)
times, names = pd.DatetimeIndex(f["times"]), f["names"]
coins = pd.read_csv(B / "coins.csv", dtype=str, keep_default_na=False)
spot = coins[coins.market == "spot"].reset_index(drop=True)
um = coins[coins.market == "um"].reset_index(drop=True)
first = int(np.argmax(times >= "2021-10-01"))
rows_ = f["m"] >= first
m, i = f["m"][rows_] - first, f["i"][rows_]
T = times[first:]
shape = (len(T), len(names))
use = np.zeros(shape, bool)
use[m, i] = True
Z = {}
for q in ("M0", "M1", "M2"):
    a = np.full(shape, np.nan)
    a[m, i] = f[f"yearly {q}"][rows_][:, 2]
    Z[q] = a
late = T >= "2022-01-01"

# ---- volatility and beta at every decision
col = pd.Series(np.arange(len(spot)), index=spot.coin)[list(names)].to_numpy()
sc = table("spot", "close")
start = pd.Timestamp("2025-01-01") - pd.Timedelta(hours=sc.shape[1] - 1)          # time of row 0 (end of the bar)
r = ((T - start) / pd.Timedelta(hours=1)).astype(int).to_numpy()
lo = r[0] + 1 - 24 * 100                                                          # 4-hour blocks end at decisions
px = pd.DataFrame(np.asarray(sc[:, lo:])[col].T).ffill(limit=120).to_numpy("float32")
ret = np.full(px.shape, np.nan, "float32")
ret[1:] = np.log(px[1:] / px[:-1])
vol = pd.DataFrame(ret).rolling(720, min_periods=240).std().to_numpy()[r - lo] * 24**.5
r4 = np.full((len(px) // 4, px.shape[1]), np.nan, "float32")
c4 = px[3::4][: len(r4)]
r4[1:] = c4[1:] / c4[:-1] - 1
g4 = (r - lo + 1) // 4 - 1
elig4 = np.zeros(r4.shape, bool)
elig4[g4] = use
mk = np.where((elig4 & np.isfinite(r4)).sum(1) > 0, np.where(elig4 & np.isfinite(r4), r4, 0).sum(1) / np.maximum((elig4 & np.isfinite(r4)).sum(1), 1), np.nan)
mk[: g4[0]] = np.nanmean(r4[: g4[0]], 1)
beta = wd.slopes(r4, mk, g4)
beta = beta[np.maximum(np.arange(len(T)) - T.hour.to_numpy() // 4, 0)]              # that of the midnight
px = ret = r4 = None

# ---- the perpetual: first live one in the table, as features.Perp
tr = table("um", "trades")
hs = table("um", "hs")
ustart = pd.Timestamp("2025-01-01") - pd.Timedelta(hours=tr.shape[1] - 1)
ru = ((T - ustart) / pd.Timedelta(hours=1)).astype(int).to_numpy()
a_spot = spot.asset[col].to_numpy() if "asset" in spot else np.array([x.split("/")[1] for x in names])
pick, count_live = np.full(shape, -1), np.zeros(shape, int)
traded = np.asarray(tr) > 0
cum = np.concatenate([np.zeros((len(tr), 1), int), np.cumsum(traded, 1)], 1)
for j, x in enumerate(a_spot):
    for k in np.flatnonzero(um.asset.to_numpy() == x):
        live = cum[k, ru + 1] - cum[k, ru - 23] > 0
        count_live[:, j] += live
        pick[live & (pick[:, j] < 0), j] = k
have = use & (pick >= 0)
hsat = np.full(shape, np.nan)
rr = np.broadcast_to(ru[:, None], shape)
hsat[have] = np.asarray(hs)[pick[have], rr[have]]
step4 = have & np.isfinite(hsat)

# ---- steps 2, 3, 5
n_ = [ranks(Z[q], use & np.isfinite(Z[q])) for q in Z]
mix = np.mean(n_, axis=0)
v = ranks(vol, use)
takes = [v, v * v, ranks(beta, use)]
score = ev.neutral(mix, use, takes)
top, low = rd.outer(score, step4)
np.savez(OUT / "steps.npz", T=T.to_numpy(), use=use, step4=step4, pick=pick, score=score, mix=mix, vol=vol, beta=beta, top=top, low=low)
L = late
print("decisions", L.sum(), "| coins of step 1, step 4 by year")
y = T.year.to_numpy()
print(pd.DataFrame({"step1": pd.Series(use.sum(1)), "perp": pd.Series(have.sum(1)), "step4": pd.Series(step4.sum(1)), "a side": pd.Series(top.sum(1))})[L].groupby(y[L]).agg(["mean", "min"]).round(1).to_string())
print("two live contracts of a coin: coin-decisions", int((count_live[L] > 1).sum()), "| same perpetual under two spot columns at once:",
      int(sum(len(p[p >= 0]) - len(np.unique(p[p >= 0])) for p in np.where(step4, pick, -1)[L])))
print("empty parts", int((top[L].sum(1) == 0).sum()))

# ---- step 7: no trade at the fill; the published filter that looks ahead
fill = np.zeros(shape, bool)
ok = ru + 2 < traded.shape[1]
at = np.nonzero(step4 & ok[:, None])
t_fill = traded[pick[at], ru[at[0]] + 2]
in24 = cum[pick[at], np.minimum(ru[at[0]] + 27, traded.shape[1])] - cum[pick[at], ru[at[0]] + 2] > 0
w = L[at[0]]
print("step 7: coin-decisions", int(w.sum()), "no trade in the fill bar", int((~t_fill[w]).sum()), "none within 24 h either (dropped in the published spread)", int((~in24[w]).sum()))
x7 = ru[at[0]] + 2 + 168
inside = x7 < traded.shape[1]
no_exit = np.zeros(len(x7), bool)
no_exit[inside] = ~traded[pick[at][inside], x7[inside]]
last = traded.shape[1] - 1 - np.argmax(traded[:, ::-1], 1)
dead = inside & (last[pick[at]] < x7)
print("no trade in the exit bar", int((no_exit & w).sum()), "of these never again", int((dead & w).sum()), "| perpetuals that end 2022-24:",
      int(((last < traded.shape[1] - 121) & (last >= ru[L][0])).sum()))
print("half-spread missing among live", int((have & ~np.isfinite(hsat))[L].sum()))

# ---- ties of the trees
t1 = [np.isfinite(z).sum() - len(np.unique(z[np.isfinite(z)])) for z in Z["M1"][L][::50]]
print("trees: share of coins with a tied forecast (every 50th decision)", round(float(np.sum(t1) / np.isfinite(Z["M1"][L][::50]).sum()), 3))
one, six = ev.ordered(Z["M1"][L][T[L].hour == 0], use[L][T[L].hour == 0]), ev.ordered(Z["M1"][L], use[L])[T[L].hour == 0]
fifths = [rd.outer(q, use[L][T[L].hour == 0]) for q in (one, six)]
print("trees at 00:00, order drawn on 1 or on 6 hours a day: share of best fifth that differs", round(float((fifths[0][0] & ~fifths[1][0]).sum() / fifths[0][0].sum()), 4))

# ---- sizes: the 42 parts at entry weights
W = top / np.maximum(top.sum(1, keepdims=True), 1) / 42 - low / np.maximum(low.sum(1, keepdims=True), 1) / 42
full = pd.DatetimeIndex(pd.date_range(T[L][0], T[-1], freq="4h"))
W = pd.DataFrame(W[L], T[L]).reindex(full).fillna(0).to_numpy()
c = np.concatenate([np.zeros((1, W.shape[1])), np.cumsum(np.where(W < 0, -W, 0), 0)])
short = c[42:] - c[:-42]
c = np.concatenate([np.zeros((1, W.shape[1])), np.cumsum(np.where(W > 0, W, 0), 0)])
long_ = c[42:] - c[:-42]
yy = full[41:].year.to_numpy()
net = np.abs(long_ - short)
print("sizes by year at entry weights (share of equity)")
print(pd.DataFrame({"gross before netting": (long_ + short).sum(1), "gross after netting": net.sum(1), "margin, half of each part": (long_ + short).sum(1) / 2,
                    "margin after netting": net.sum(1) / 2, "largest short": short.max(1), "coins short above 4%": (short > .04).sum(1),
                    "money short above 4%": np.maximum(short - .04, 0).sum(1), "coins long and short at once": ((long_ > 1e-9) & (short > 1e-9)).sum(1)}).groupby(yy).mean().round(3).T.to_string())

# ---- moves of 45% between fill and exit among ALL coins of step 4, entry at every decision
op, hi, lw, cl = (np.asarray(table("um", q)) for q in ("open", "high", "low", "close"))
H, Lw = (pd.DataFrame(np.where(np.isfinite(q), q, fil).T) for q, fil in ((hi, -np.inf), (lw, np.inf)))
fwdmax = H[::-1].rolling(168, min_periods=1).max()[::-1].to_numpy().T
fwdmin = Lw[::-1].rolling(168, min_periods=1).min()[::-1].to_numpy().T
e = op[pick[at], ru[at[0]] + 2]
up = fwdmax[pick[at], ru[at[0]] + 2] / e - 1
dn = fwdmin[pick[at], ru[at[0]] + 2] / e - 1
k = w & np.isfinite(e)
print("position-weeks of all coins with a high 45% above, a low 45% below entry, by year")
print(pd.DataFrame({"up": up[k] >= .45, "up 100%": up[k] >= 1, "down": dn[k] <= -.45}, index=y[at[0]][k]).groupby(level=0).mean().round(5).to_string())
# does the hour that touches 45% also pass 50%?
hit = np.flatnonzero(k & (up >= .45))
rng = np.random.default_rng(1)
hit = rng.choice(hit, min(4000, len(hit)), replace=False)
over = []
for q in hit:
    p, s = pick[at][q], ru[at[0][q]] + 2
    rise = hi[p, s:s + 168] / e[q] - 1
    b = np.argmax(rise >= .45)
    over.append(rise[b] >= .50)
print("of the up moves: share whose first hour above 45% also passes 50%", round(float(np.mean(over)), 3))

# ---- unit changes inside a perpetual: jumps between two traded bars
fc = pd.DataFrame(cl.T).ffill().to_numpy().T
jump = np.abs(np.log(op[:, 1:] / fc[:, :-1]))
jump[~np.isfinite(jump)] = 0
q = np.argwhere(jump > .4)
print("perpetuals: open 49% or more away from the last close, 2022 on")
for a, b in q:
    t = ustart + pd.Timedelta(hours=int(b) + 1)
    if t >= pd.Timestamp("2021-12-25"):
        gap = b - np.flatnonzero(traded[a, : b + 1])[-1]
        print("  ", um.coin[a], t, "ratio", round(float(op[a, b + 1] / fc[a, b]), 3), "hours without trade", int(gap), "| in step 4 the week before:", bool((step4 & (pick == a))[(T > t - pd.Timedelta(days=8)) & (T <= t)].any()))
# ---- is the perpetual the same coin? daily log returns of spot and perpetual
bad = []
for j in range(shape[1]):
    for p in np.unique(pick[step4[:, j], j]):
        w_ = step4[:, j] & (pick[:, j] == p) & (T.hour == 0)
        d = r[w_]
        if len(d) < 30:
            continue
        s_, u_ = np.asarray(sc[col[j]])[d], cl[p][ru[w_]]
        ds, du = np.diff(np.log(s_)), np.diff(np.log(u_))
        g = np.isfinite(ds) & np.isfinite(du) & (np.diff(d) == 24)
        if g.sum() > 20:
            bad.append((names[j], um.coin[p], int(g.sum()), np.corrcoef(ds[g], du[g])[0, 1], np.abs(ds[g] - du[g]).max()))
bad = pd.DataFrame(bad, columns=["spot", "um", "days", "corr", "largest gap"])
print("pairs", len(bad))
print(bad.sort_values("corr").head(6).to_string())
print(bad.sort_values("largest gap").tail(6).to_string())
# ---- funding stamps missing: traded perpetuals of step 4 without any rate in 24 hours
fu = np.asarray(table("um", "funding"))
some = np.concatenate([np.zeros((len(fu), 1)), np.cumsum(np.isfinite(fu) & (fu != 0), 1)], 1)
no = some[pick[at], ru[at[0]] + 1] - some[pick[at], ru[at[0]] - 23] == 0
print("coin-decisions of step 4 without a funding stamp in the 24 hours before:", int((no & w).sum()), "of", int(w.sum()), "| by year", pd.Series(no[w]).groupby(y[at[0]][w]).mean().round(4).to_dict())
