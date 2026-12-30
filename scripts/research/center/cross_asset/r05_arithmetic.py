# ruff: noqa: E501
"""cross_asset-r05, point 5: what the stack should bring. Assumed gains (the fair figures of the parts' own pages) and measured swings and links.
The means of all series are taken out before anything is added up, so no return of the joint book is computed or shown."""
import sys

import numpy as np
import pandas as pd
from r05_parts import COINS, table
from scipy.stats import norm

STAKE, ACCOUNT, BILL, SPREAD, FAIL, MOVE = .20, .10, .0425, .025, .01, .0003   # FAIL: assumed chance a year that the exchange fails; MOVE: cost of the resets, assumed
PREMIUM = {"SPY": .054, "QQQ": .054}                                            # growth a year above bills, the desk's figure for SPY, taken for both
T, C = table()
K = C.dropna()
swing = K.std() * 365**.5
sharpe = {"trend": (.5, .7, .9), "america": (0, .3, .6)}
fair = pd.DataFrame({"low end": [.06, .5 * swing.trend, 0], "fair": [.065, .7 * swing.trend, .3 * swing.america], "high end": [.07, .9 * swing.trend, .6 * swing.america]}, index=COINS)
fair["skeptic"] = [.05, .062, .012]                                             # notes/cross_asset-r05_skeptic.md, point 2; the figure to reckon with
fair["half"], fair["zero"] = fair.skeptic / 2, 0.0
ERROR = .02                                                                     # how far the yearly gain of the three stakes together may lie off, one error, points of the net worth (judgement)
fair["ranking alone fair"] = [.065, 0, 0]
print("assumed gain a year on a stake, in %\n", (fair * 100).round(1).to_string(), "\nswing of a stake", swing.round(3).to_dict())

J = T[["SPY", "QQQ", *COINS]].dropna()
D = J - J.mean()                                                                # the links and swings, no gain left
coin_year = lambda s: float((K @ np.full(3, s)).std() * 365**.5)               # noqa: E731
print(f"\nswing of the three together at stakes of 20%: {coin_year(.2):.2%} by calendar days, {float((D[COINS].sum(axis=1) * .2).std() * 252**.5):.2%} by sessions; if unlinked {float((swing**2).sum()**.5 * .2):.2%}; by month {float((J[COINS].sum(axis=1) * .2).groupby(pd.Grouper(freq='ME')).sum().std() * 12**.5):.2%}")

FORMS = {"the rule": (1.0, .20, .10, 1), "half the size": (1.0, .10, .05, 1), "account out of the fund": (.9, .20, .10, 0)}
rows = []
for core in ("SPY", "QQQ"):
    vc = D[core].var() * 252
    mc = PREMIUM[core] + vc / 2
    for form, (fund, stake, acc, loan) in FORMS.items():
        joint = fund * D[core] + stake * D[COINS].sum(axis=1)
        lead = joint - D[core]
        te, vj = lead.std() * 252**.5, joint.var() * 252
        for case in fair:
            coins = float(fair[case].sum() * stake)
            cost = acc * (BILL + SPREAD) if loan else acc * BILL                # without a loan the account gives up the bills (the fund's premium goes in line `mean`)
            mean = coins - cost - FAIL * acc - MOVE + (fund - 1) * mc
            g = mean - (vj - vc) / 2
            rows.append({"core": core, "form": form, "case": case, "coins": coins, "loan etc": -(cost + FAIL * acc + MOVE), "lead mean": mean, "lead growth": g, "swing of lead": te,
                         **{f"ahead {n}y": norm.cdf(g * n / (te**2 * n + (ERROR * stake / .2 * n * (case not in ("zero", "half")))**2)**.5) for n in (1, 3, 5)}, "years to t 1.65": (1.65 * te / mean)**2 if mean > 0 else np.nan, "swing": vj**.5, "core swing": vc**.5})
R = pd.DataFrame(rows)
f = {c: "{:.1%}".format for c in ("coins", "loan etc", "lead mean", "lead growth", "swing of lead", "swing", "core swing")} | {c: "{:.0%}".format for c in ("ahead 1y", "ahead 3y", "ahead 5y")} | {"years to t 1.65": "{:.0f}".format}
print("\n", R.to_string(index=False, formatters=f))
one = R[(R.core == "SPY") & (R.form == "the rule")].set_index("case")
mix = {n: np.mean([norm.cdf(one.loc[c, "lead growth"] * n**.5 / one.loc[c, "swing of lead"]) for c in ("skeptic", "half", "zero")]) for n in (1, 3, 5)}
print("ahead of SPY if the truth is the skeptic's figure, half of it or zero with one chance in three each:", {k: f"{v:.0%}" for k, v in mix.items()}, "mean lead", f"{one.loc[['skeptic', 'half', 'zero'], 'lead mean'].mean():.1%}")
print("break-even: the coins' gains may shrink to", f"{(-one.loc['skeptic', 'loan etc']) / one.loc['skeptic', 'coins']:.0%}", "of the skeptic's figure")
S0 = one.loc["skeptic", "lead mean"]
print("lead at the skeptic's gains", f"{S0:.2%}; also charged one lost account in 20 years by forced closing of the winning side {S0 - ACCOUNT / 20:.2%}; and exchange failure at 3 instead of 1 in 100 {S0 - ACCOUNT / 20 - .02 * ACCOUNT:.2%}; a quarter of the coins' gains taxed besides {S0 - ACCOUNT / 20 - .02 * ACCOUNT - .25 * one.loc['skeptic', 'coins']:.2%}")
for case in ("skeptic", "fair"):
    c60 = fair[case].sum() * .2
    mc = PREMIUM["SPY"] + D.SPY.var() * 126
    print(f"fully paid stakes, 60% of the net worth, {case}: out of the fund {c60 - .6 * (mc + BILL):.1%}, all by loan {c60 - .6 * (BILL + SPREAD):.1%} a year")
print(f"the same loan put into 10% more SPY: lead {ACCOUNT * (PREMIUM['SPY'] + D.SPY.var() * 126 - SPREAD):.2%} a year")
print("a lead with t above 1.65 after two years:", {c: f"{1 - norm.cdf(1.65 - one.loc[c, 'lead mean'] * 2**.5 / one.loc[c, 'swing of lead']):.0%}" for c in ("fair", "skeptic", "zero")}, "| coins below zero after two years:", {c: f"{norm.cdf(-one.loc[c, 'coins'] * 2**.5 / one.loc[c, 'swing of lead']):.0%}" for c in ("fair", "skeptic", "zero")})

# ---- falls: blocks of 20 sessions drawn from the common years, assumed gains put back
rng = np.random.default_rng(5)


def falls(core, case, fund=1.0, stake=.2, acc=.1, loan=1, years=5, n=4000):
    L, X = years * 252, D[[core, *COINS]].to_numpy()
    s = rng.integers(0, len(X), (n, L // 20 + 1))
    i = (s[:, :, None] + np.arange(20)).reshape(n, -1)[:, :L] % len(X)
    vc = D[core].var() * 252
    base = X[i, 0] + (PREMIUM[core] + vc / 2 + BILL) / 252
    cost = acc * (BILL + SPREAD) * loan + FAIL * acc + MOVE
    both = fund * base + stake * X[i, 1:].sum(axis=2) + (stake * fair[case].sum() - cost) / 252
    out = []
    for y in (base, both):
        e = np.cumprod(1 + y, axis=1)
        out.append((1 - e / np.maximum(np.maximum.accumulate(e, axis=1), 1)).max(axis=1))
    return out


for core in ("SPY", "QQQ"):
    for case in ("fair", "skeptic", "half", "zero"):
        a, b = falls(core, case)
        print(f"largest loss in five years, {core}, {case}: index alone middle {np.median(a):.0%}, one in twenty {np.quantile(a, .95):.0%} | stack middle {np.median(b):.0%}, one in twenty {np.quantile(b, .95):.0%} | stack's loss larger in {np.mean(b > a):.0%}")

# ---- the coin account: how far it falls between two resets, and how often the brake pulls (deviations plus the assumed gain)
G = pd.read_parquet(sys.argv[1] + "/gross.parquet")["all three"].reindex(K.index).ffill()
for case in ("fair", "zero"):
    x = (K - K.mean()).sum(axis=1) * STAKE + STAKE * fair[case].sum() / 365
    m = x.groupby([x.index.year, x.index.month])
    path = ACCOUNT + m.cumsum()
    low = path.groupby([x.index.year, x.index.month]).min()
    print(f"coin account ({case}): worst day {x.min():.2%} of the net worth, worst 5 days {x.rolling(5).sum().min():.2%}, worst 21 {x.rolling(21).sum().min():.2%}; lowest between resets {path.min():.1%}; months below 5%: {int((low < .05).sum())} of {len(low)}, below 2.5%: {int((low < .025).sum())}; positions over account: mean {float((G * STAKE / path).mean()):.1f}, most {float((G * STAKE / path).max()):.1f}, days over eight {int((G * STAKE / path > 8).sum())} of {len(path)}")
