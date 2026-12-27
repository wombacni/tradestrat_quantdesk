# ruff: noqa: E501
"""US39 defensive stock books for the calm half of a two-part portfolio (fixed before the run, 26 Dec 2026).

a: the plain calm book of the S&P 500 (US16) with SPY sold short at its beta of the last 252 sessions, reset monthly
   (known at the signal, traded at the next close); b: US23 c in S and R, half each, hedged the same way with SPY
   and IWM, half the beta to each; c: calm half of staples, health care and utilities in the S&P 500, equal weight,
   unhedged. Free money of a hedged book: the book is paid from cash, the short earns nothing (conservative).
Yardsticks: T-bills, SPY; loss, 2018 Q4, Q1 2020, correlation to SPY, and half and half with SPY.
"""

import warnings

import numpy as np
import pandas as pd
from us23_compare_lib import calm_only, his, scores
from us23_scrutiny import month
from v2_batch import Large, log
from v2_core import END, Panel, line, run

from quantdesk import us_panel

warnings.filterwarnings("ignore")


def hedge(p, book, legs):
    """Daily return of the book less its trailing beta in ``legs`` (short, 2 bp a side, 0.5% a year borrow)."""
    x = pd.concat([book, legs], axis=1).dropna()
    m = x[legs.columns].mean(axis=1)
    b = x.iloc[:, 0].rolling(252, min_periods=120).cov(m) / m.rolling(252, min_periods=120).var()
    out, beta = [], np.nan
    marks = {p.days[t] for t in p.signals}
    pend = None
    for d in x.index:
        if beta == beta:
            r = x.iloc[:, 0][d] - beta * m[d] - beta * 0.005 / 252
            if pend is not None:
                r -= abs(pend - beta) * 2e-4
        else:
            r = np.nan
        out.append(r)
        if pend is not None:
            beta, pend = pend, None
        if d in marks and b[d] == b[d]:
            pend = b[d]
    return pd.Series(out, x.index)


def tell(name, r, spy, rf, tag):
    x = pd.concat([r, spy, rf], axis=1, keys=["r", "spy", "rf"]).dropna()
    m = month(x)
    a = line(x["r"])
    mix = line((x["r"] + x["spy"]) / 2)
    ex = m["r"] - m["rf"]
    q = lambda a_, b_: (1 + x["r"].loc[a_:b_]).prod() - 1  # noqa: E731
    fig = (
        f"{a['ret']:.1%} vol {a['vol']:.1%} loss {a['loss']:.0%} Sharpe {ex.mean() / ex.std() * 12**0.5:.2f} corr SPY {m['r'].corr(m['spy']):.2f} T-bills {line(x['rf'])['ret']:.1%}; "
        f"2018Q4 {q('2018-10-01', '2018-12-31'):+.1%} Q1 2020 {q('2020-01-01', '2020-03-31'):+.1%}; half with SPY {mix['ret']:.1%} loss {mix['loss']:.0%} "
        f"(SPY {line(x['spy'])['ret']:.1%}, {line(x['spy'])['loss']:.0%})"
    )
    y = ((1 + x["r"]).groupby(x.index.year).prod() - 1).round(3).to_dict()
    print(name, x.index[0].date(), fig, y)
    log(
        "US39",
        name,
        f"{tag} {x.index[0].date()} to {x.index[-1].date()}",
        "2nd agent engine: " + fig,
    )


L = Large()
calm = run(L, calm_only(L))
tell("a", hedge(L, calm, L.spy.to_frame("SPY")), L.spy, L.rf, "L")
bk = {}
for t in L.signals:
    x = scores(L, t)
    x = x[x["sector"].isin(["Consumer Defensive", "Health Care", "Utilities"]) & (x["v"] <= 0.5)]
    bk[t] = {j: 1 / len(x) for j in x.index}
tell("c", run(L, bk), L.spy, L.rf, "L")
b = []
for t in "SR":
    p = Panel(t)
    b.append(run(p, his(p)))
q = (
    us_panel.load(["sp400"], start="2017-01-03", end=END, lookback=252, extra=["IWM"])
    .close["IWM"]
    .pct_change()
)
legs = pd.DataFrame({"SPY": p.spy, "IWM": q})
tell("b", hedge(p, (b[0] + b[1]) / 2, legs), p.spy, p.rf, "S+R")
tell("b unhedged, for comparison", (b[0] + b[1]) / 2, p.spy, p.rf, "S+R")
