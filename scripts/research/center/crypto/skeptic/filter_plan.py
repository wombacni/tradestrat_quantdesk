# ruff: noqa: E501
"""Skeptic, plan of the screen cr_america_market_filter: what follows from the parent's POSITIONS and from Bitcoin's states, before any figure.
Days to 31 December 2024 only. No return of a filtered book, of a cut side, or of a bet with its sign is computed; only sizes, betas, costs and deviations."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/coin_premia"), str(ROOT / "scripts/research/neutral")]
import regions_screen as reg  # noqa: E402
from crypto_books import scaled  # noqa: E402
from crypto_signals import banded, load, returns, signals, weights  # noqa: E402

A, E = "2021-04-01", "2024-12-29"
P = load(reg.STORE / "nl_results/coin_neutral/panel/h00", "2024-12-31")
assert P["close"].index.max() <= pd.Timestamp("2024-12-31")
_, ok, vol, beta, mkt = signals(P)
R = returns(P)
_, Z = reg.four(P, ok, "daily_full")
s = (Z["us_premium"].fillna(0) + Z["us_share"].fillna(0)).where(Z["us_premium"].notna())
F = reg.CFG["final"]["regions"]
H = banded(scaled(weights(s, vol, beta, ok & s.notna()), P, R), ok, F["rate"], F["band"])
h = H.loc[A:E]
L, S = h.clip(lower=0), h.clip(upper=0)
long, short, net = L.sum(axis=1), -S.sum(axis=1), h.sum(axis=1)
print("long side", round(long.mean(), 2), "short side", round(short.mean(), 2), "| parent's own net position: mean", round(net.mean(), 3), "mean size", round(net.abs().mean(), 3), "largest", round(net.abs().max(), 2), "| as a share of one side", round((net.abs() / ((long + short) / 2)).mean(), 3))
b = beta.loc[A:E]
bl, bs = (L * b).sum(axis=1) / long, (-S * b).sum(axis=1) / short
print("beta to the mean coin used by the book (shrunk): longs", round(bl.mean(), 2), "shorts", round(bs.mean(), 2), {str(y): (round(bl[bl.index.year == y].mean(), 2), round(bs[bs.index.year == y].mean(), 2)) for y in range(2021, 2025)})
r = P["close"].pct_change(fill_method=None)
m = r.where(ok.shift(1).fillna(False).astype(bool)).mean(axis=1)
raw = {}
for n, w in (("longs", L), ("shorts", -S)):                          # realised beta of each side: a slope, its mean return is not printed
    x = (w.div(w.sum(axis=1), axis=0) * R.loc[A:E].fillna(0)).sum(axis=1)
    y = R.where(ok).mean(axis=1).loc[A:E]
    raw[n] = round(x.cov(y) / y.var(), 2)
print("realised beta of a side to the mean coin", raw)
y = R.where(ok).mean(axis=1).loc[A:E]
print("deviation of the mean coin a year", round(y.std() * 365**.5, 2))
btc = P["close"]["BTCUSDT"]
import glob  # noqa: E402

q = [f for f in glob.glob(str(reg.STORE / "nl_results/coin_premia/dev/spot_close.parquet"))]
sp = pd.read_parquet(q[0]).loc[:"2024-12-31"]["BTCUSDT"].dropna()
ema = lambda x, n: x.ewm(span=n, adjust=False).mean()  # noqa: E731
print("Bitcoin spot from", sp.index[0].date(), "| label check, spot row against the perpetual's 00:00 close of the same label: median gap", round(float((sp / btc - 1).abs().loc[A:E].median()), 5), "and one day off", round(float((sp / btc.shift(1) - 1).abs().loc[A:E].median()), 5))
side = {}
for nm, f, g in (("A", ema(sp, 20), ema(sp, 200)), ("B", sp, ema(sp, 200)), ("C", ema(sp, 50), ema(sp, 200))):
    up = (f > g).loc[A:E]
    c = up.ne(up.shift()).cumsum()
    ln = up.groupby(c).size()
    print(nm, "share of days rising", round(up.mean(), 2), "phases", len(ln), "lengths in days", ln.tolist()[:14], "blocks of 60 days in the span", round(len(up) / 60))
    side[nm] = up
up = side["A"].reindex(h.index).ffill().astype(bool)
cut = long.where(~up, short)
half = 0.5 * cut
dev = (half * y).std() * 365**.5
yrs = len(h) / 365
print("main form: average net position it opens", round(half.mean(), 2), "of the money | deviation of filter less parent, about", round(dev, 3), "a year (size only), the parent aims at 0.15 | smallest lead in points a year seen at 80% power", round(2.49 * dev / yrs**.5, 3),
      "| in Sharpe at the parent's volatility", round(2.49 * dev / yrs**.5 / 0.12, 2))
hs = P["hs"].ffill(limit=5).fillna(20e-4)
d = H.diff().abs()
for fee in (5, 10, 25):
    c = (d * (fee * 1e-4 + hs)).loc[A:E]
    on = (c.where(h > 0, 0).sum(axis=1).where(~up, c.where(h < 0, 0).sum(axis=1))).mean() * 365
    mw = ok.astype(float).div(ok.sum(axis=1), axis=0)                 # the mean coin, daily equal weights
    bet = mw.mul((half * np.where(up, 1, -1)).reindex(mw.index).fillna(0), axis=0)
    cb = (bet.diff().abs() * (fee * 1e-4 + hs)).loc[A:E].sum(axis=1).mean() * 365
    both = ((H + bet).diff().abs() * (fee * 1e-4 + hs)).loc[A:E].sum(axis=1).mean() * 365
    par = c.sum(axis=1).mean() * 365
    print(f"fee {fee}: parent costs {par:.2%} a year, of it on the side in the way {on:.2%} | the bet alone {cb:.2%} | parent and bet traded as one {both:.2%}, booked apart {par + cb:.2%}")
# coverage of a 90% interval with 60-day blocks when each market phase has its own drift
rng = np.random.default_rng(2)
ln = up.groupby(up.ne(up.shift()).cumsum()).size().to_numpy()
who = np.repeat(np.arange(len(ln)), ln)
n = len(who)
for drift in (0.0, 0.1, 0.2):                                         # deviation between phases of the difference's yearly mean
    for block in (60, 180):
        hit = 0
        for _ in range(400):
            v = rng.normal(0, drift, len(ln))[who] / 365 + rng.normal(0, dev / 365**.5, n)
            new = rng.random((400, n)) < 1 / block
            new[:, 0] = True
            st = rng.integers(0, n, (400, n))
            k = np.maximum.accumulate(np.where(new, np.arange(n), 0), axis=1)
            mean = v[(np.take_along_axis(st, k, 1) + np.arange(n) - k) % n].mean(axis=1)
            lo, hi = np.quantile(mean, [.05, .95])
            hit += lo <= 0 <= hi
        print("made-up differences, spread of the phases' drift", drift, "blocks", block, "true value inside the 90% interval in", round(hit / 4), "of 100")
