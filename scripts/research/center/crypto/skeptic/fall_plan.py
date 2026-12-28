# ruff: noqa: E501, B007, B023
"""Skeptic, plan cr_fall_goes_on, before the freeze. Days to 31 December 2024.

Printed: counts, caps, sizes, betas, deviations, correlations and how often the plan's conditions hold when a made-up effect is added to CENTRED outcomes.
Every case's outcome is centred (its setting's mean by day of holding taken out) in the moment it is built; no mean, sign or sum of the rule is printed or kept.
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/neutral")]
from crypto_signals import load  # noqa: E402

S = Path(os.environ["QUANTDESK_STORE"])
DEV = S / "nl_results/crypto_base/dev"
END, T0 = pd.Timestamp("2024-12-31"), pd.Timestamp("2020-01-01")
FIVE = ("LUNA", "FTT", "SRM", "ANC", "RAY")
P = load(S / "nl_results/coin_neutral/panel/h00", END)
c, q, fl = P["close"], P["quote"], P["fill_last"]
assert c.index.max() <= END
nm = pd.read_csv(DEV / "coins.csv").query("market=='um'").symbol.tolist()
hi, cl = (np.load(DEV / f"um_60/{k}.npy", mmap_mode="r") for k in ("high", "close"))
old = c.notna().cumsum() >= 60
med = q.rolling(30, min_periods=25).median()
lv = np.log(c).diff().rolling(30, min_periods=25).std()
alive = old & c.notna() & (q > 0)
ret = {n: c / c.shift(n) - 1 for n in (1, 2, 3)}
who = {n: alive & (med.shift(n) >= 1e6) for n in (1, 2, 3)}
rel = {n: (1 + ret[n]).div(1 + ret[n].where(who[n]).median(axis=1), axis=0) - 1 for n in (1, 2, 3)}
calm = (rel[1] > -.1) & (rel[2] > -.1) & (rel[3] > -.1)
rr = c.pct_change(fill_method=None)
mean_coin = rr.where(who[1].shift(1).fillna(False).astype(bool)).mean(axis=1)
cov = rr.mul(mean_coin, axis=0).rolling(60, min_periods=40).mean() - rr.rolling(60, min_periods=40).mean().mul(mean_coin.rolling(60, min_periods=40).mean(), axis=0)
beta0 = cov.div(mean_coin.rolling(60, min_periods=40).var(), axis=0)
idx = c.index
SET = [(n, d, h) for n in (1, 2, 3) for d in (.2, .3) for h in (2, 4, 6)]


def row(coin, t):
    a = int((t - T0) / pd.Timedelta(hours=1))
    for i, x in enumerate(nm):
        if x == coin.split("#")[0] and np.isfinite(cl[i, a]) and abs(cl[i, a] / fl.at[t, coin] - 1) < 1e-3:
            return i, a
    return None, a


cases, few, lost = [], 0, 0
skipped = {"three a day": 0, "sixty per cent": 0}
size = {}
for si, (n, d, h) in enumerate(SET):
    hit = who[n] & (rel[n] <= -d)
    hit[[x for x in ("BTCUSDT", "ETHUSDT") if x in hit]] = False
    new = hit & ~(hit.shift(1).rolling(5, min_periods=1).max().fillna(0).astype(bool))
    until = {}
    for t in idx[(idx >= "2022-01-01") & (idx <= "2024-12-24")]:
        now = list(new.columns[new.loc[t]])
        until = {k: v for k, v in until.items() if v > t}
        if len(now) > 3:
            skipped["three a day"] += len(now) - 3
            now = list(med.shift(n).loc[t, now].sort_values(ascending=False).index[:3])
        for x in now:
            if len(until) >= 6:
                skipped["sixty per cent"] += 1
                continue
            F1, F2 = np.log(med.shift(n).loc[t]), np.log(lv.shift(n).loc[t])
            can = who[n].loc[t] & calm.loc[t] & F1.notna() & F2.notna()
            can[list(until) + now + [x]] = False
            k = list(can.index[can])
            if len(k) < 5:
                few += 1
                continue
            u = ((F1[k] - F1[x]) / F1[k].std()) ** 2 + ((F2[k] - F2[x]) / F2[k].std()) ** 2
            m5 = list(u.sort_values().index[:5])
            i, a = row(x, t)
            if i is None:
                lost += 1
                continue
            until[x] = t + pd.Timedelta(days=h)
            j = idx.get_loc(t)
            path = np.array([fl.iat[j + s, fl.columns.get_loc(x)] / fl.at[t, x] - 1 for s in range(h + 1)])
            hedge = np.array([(fl.iloc[j + s][m5] / fl.loc[t, m5] - 1).mean() for s in range(h + 1)])
            H = np.asarray(hi[i, a + 1: a + 1 + 24 * h]) / fl.at[t, x] - 1
            s0 = np.flatnonzero(H >= .2)
            stop = len(s0) > 0
            if stop:
                g = s0[0]
                paid = -.5 if H[g] >= .45 else -float(H[g])
                dd = g // 24
                l5 = hedge[dd] + (hedge[dd + 1] - hedge[dd]) * (g % 24 + 1) / 24          # the five at the stop, between two marks
                pair = np.concatenate([(-path + hedge)[: dd + 1], np.full(h - dd, paid + l5)])
            else:
                pair = -path + hedge
            cases.append({"si": si, "t": t, "j": j, "coin": x, "five": x.startswith(FIVE), "stop": stop, "pnl": np.diff(pair), "sx": np.diff(path), "sh": np.diff(hedge),
                          "b": beta0.shift(n).at[t, x], "b5": beta0.shift(n).loc[t, m5].mean(), "v": lv.shift(n).at[t, x], "v5": lv.shift(n).loc[t, m5].mean(), "m": [mean_coin.iat[min(j + s + 1, len(idx) - 1)] for s in range(h)]})
C = pd.DataFrame(cases)
for si, (_, _, h) in enumerate(SET):                                                       # centre at once
    w = C.index[C.si == si]
    M = np.vstack(C.pnl[w])
    M = M - M.mean(axis=0)
    for k, v in zip(w, M, strict=True):
        C.at[k, "pnl"] = v
print("cases in 18 settings", len(C), "| by year", C.t.dt.year.value_counts().sort_index().to_dict(), "| left out by the cap of three a day", skipped["three a day"], "by sixty per cent", skipped["sixty per cent"], "| fewer than five candidates", few, "| no hourly row", lost)
ev = C.sort_values(["coin", "t"])
ev["fall"] = (ev.coin.ne(ev.coin.shift()) | (ev.t.diff().dt.days > 8)).cumsum()
C["fall"] = ev.fall
print("separate falls (one coin, gaps under nine days)", C.fall.nunique(), "| settings a fall fills, median and most", int(C.groupby("fall").si.nunique().median()), C.groupby("fall").si.nunique().max(), "| falls by year", C.groupby("fall").t.min().dt.year.value_counts().sort_index().to_dict())
print("share stopped by hold", C.assign(h=[SET[i][2] for i in C.si]).groupby("h").stop.mean().round(2).to_dict())
print("before the fall: beta of the coin", round(C.b.median(), 2), "its five", round(C.b5.median(), 2), "| deviation a day", round(C.v.median(), 3), "its five", round(C.v5.median(), 3))
sx, sh, m = (np.concatenate(C[k].tolist()) for k in ("sx", "sh", "m"))
ok = np.isfinite(sx) & np.isfinite(sh) & np.isfinite(m)
sx, sh, m = sx[ok], sh[ok], m[ok]
B = lambda y: round(float(np.cov(y, m)[0, 1] / m.var(ddof=1)), 2)  # noqa: E731
print("while held, centred daily moves of the fixed money: beta to the mean coin, fallen", B(sx), "five", B(sh), "| deviation a day", round(sx.std(), 3), round(sh.std(), 3), "| correlation of the two legs", round(np.corrcoef(sx, sh)[0, 1], 2))
lo = m < np.quantile(m, .2)
up = m > np.quantile(m, .8)
print("slope in the fifth of days when the mean coin moved most down, up: fallen", [round(float(np.polyfit(m[k], sx[k], 1)[0]), 2) for k in (lo, up)], "five", [round(float(np.polyfit(m[k], sh[k], 1)[0]), 2) for k in (lo, up)])
# the calendar of the book
days = idx[(idx >= "2022-01-01") & (idx <= "2024-12-31")]
D = len(days)
off = idx.get_loc(days[0])
G, load_ = np.zeros((D, 18)), np.zeros((D, 18))
for r in C.itertuples():
    for s, v in enumerate(r.pnl):
        if r.j - off + s < D:
            G[r.j - off + s, r.si] += .1 * v
            load_[r.j - off + s, r.si] += .1
bk = G.mean(axis=1)
print("money at work, short side, mean", round(load_.mean(), 3), "ninetieth percentile", round(np.quantile(load_.mean(axis=1), .9), 3), "most", round(load_.mean(axis=1).max(), 2), "| days with nothing open", round((load_.sum(axis=1) == 0).mean(), 2))
print("centred book: deviation a year", round(bk.std() * 365**.5, 3), {int(y): round(bk[days.year == y].std() * 365**.5, 3) for y in (2022, 2023, 2024)}, "| mean correlation of two settings", round((np.corrcoef(G.T).sum() - 18) / 306, 2), "| largest share of variance in ten days", round(np.sort((bk - bk.mean()) ** 2)[-10:].sum() / ((bk - bk.mean()) ** 2).sum(), 2))
hourly = pd.DataFrame(np.asarray(cl[:, :]).T).pct_change(fill_method=None).mean(axis=1)
when = T0 + pd.to_timedelta(np.arange(len(hourly)) + 0, unit="h")
print("hours in which the mean of all contracts fell 15% or more, 2020 to 2024:", [str(when[k])[:13] for k in np.flatnonzero(hourly.to_numpy() <= -.15)], "| 10% or more:", [str(when[k])[:13] for k in np.flatnonzero(hourly.to_numpy() <= -.10)])
C.to_pickle(Path(os.environ["TMPDIR"]) / "fall_cases_centred.pkl")
np.save(Path(os.environ["TMPDIR"]) / "fall_n.npy", load_)
