# ruff: noqa: E501
"""Area `breadth_gates` (and `cross_fund`): shared code and THE PLAN, written before any return was computed (27 Dec 2026).

Development only: every series is cut at 2021-12-31 on reading. Signal on data through day t, traded at the close of t+1.
Costs a side: SPY QQQ 2 bp, IWM MDY IJR 5 bp, sector funds 5 bp; doubled beside. Idle money at the T-bill rate.

BG01 IN42 replication (s1_in42.py). Rule frozen from the intraday area: washout = share of units below their own 10-session mean
  >= 8/9 AND the held index above its 200-session mean; hold the index 3 sessions (overlapping thirds).
  Sets: S&P 500 members -> SPY 2001-21 (daily store, SURVIVORS; 2017-21 also us_panel with the dead); Nasdaq-100 members -> QQQ
  2007-21 (survivors); S&P 600 members -> IWM 2016-21 (us_panel); French 10 industries -> US market 1927-2000 (years IN42 never saw).
  Variants: v1 the written share 8/9 (headline); v2 (member sets only) the share that gives as many washed uptrend days as IN42's
  nine funds, set from counts only; v3 (industry set only) 30 industries. Control: the index itself under its 10-session mean, uptrend.
BG02 IN28 on other data: not run again (IN37 already did the session-after-down-in-fear rule on 15 indices).
BG03 breadth level as an exit (s2_gates.py): v1 out while the share above the 200-day mean < 50%; v2 the same with the 50-day mean;
  v3 second key: out only if the index is under its 10-month mean AND the 200-day share < 50%.
BG04 new 52-week highs less lows: v1 out while the 10-day mean of (highs - lows)/members < 0; v2 second key with the 10-month mean.
BG05 advance-decline line: v1 out while the line is under its 200-day mean; v2 divergence: line under it AND index above its own.
BG06 thrust after washout, as an early way back over the 10-month filter (in for 126 sessions): v1 Zweig (10-day EMA of
  advancers/(adv+dec) from below 0.40 to above 0.615 within 10 sessions); v2 share above 50-day mean from below 15% to above 50% within 20.
  All gates: decided in quarters (sessions 5, 10, 15, last), BG06 daily; same days, against plain 10-month trend and the turning point,
  and against the index held at the gate's average share; falls of 14% or more, 3-year windows, bootstrap.
  Books: S&P 500 fund 2001-21; desk momentum books S5 (2005-21, S&P breadth), N5 (2007-21, Nasdaq breadth) for BG03 v1-v3 only.
BG07 put/call (s3_putcall.py), 10-day mean of the ratio against its trailing 252 sessions: v1 total ratio above its 90th percentile ->
  hold the index the next 10 sessions; v2 total ratio below its 10th percentile -> out; v3 as v1 with the equity ratio (2004-19).
  Comparisons: the same forms with the VIX in place of the ratio, and SPY under its 10-day mean.
BG08 stress vote (s2_gates.py): exposure = 1 - (votes of: under 10-month mean, 200-day share < 50%, VIX > VIX3M)/3. One form.
cross_fund (s4_cross.py), one form each: CF24 producer after commodity (GDX/GLD, XLE/USO, COPX/CPER): weekly, hold the producer for
  a week when the commodity's 5-day return less the producer's return/beta is above one trailing sd. CF25 morning leads (HYG->XLF,
  CPER->XLB, UUP->EEM, TLT->XLU): move to 12:00 beyond one sd, follow in the target from 12:05 to the close (TLT sign as is).
  CF26 neighbour momentum: trend of the 3 most correlated other funds, long those positive, weekly, against own trend.
  CF27 weak against strong sector funds (12-1) from 8 to 4 sessions before the month end.
"""

import csv
import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "portfolio"))
sys.path.insert(0, str(HERE.parents[3]))
import lib as pl  # noqa: E402

STORE = pl.STORE
EXT = STORE / "ext"
END = pd.Timestamp("2021-12-31")
SCR = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/breadth_gates")


def log(idea, variant, period, figure, note=""):
    p = HERE / "trials.csv"
    new = not p.exists()
    with p.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["idea", "variant", "period", "figure", "note", "date"])
        w.writerow([idea, variant, period, str(figure), note, str(dt.date.today())])


def etf(col="adj_close", tick=("SPY",)):
    d = pd.read_parquet(EXT / "etf_daily/clean/daily.parquet", columns=["date", "ticker", col], filters=[("date", "<=", END), ("ticker", "in", list(tick))])
    d = d if "date" in d.columns else d.reset_index()
    assert d.date.max() <= END
    return d.pivot(index="date", columns="ticker", values=col)


def stats(r, bench=None):
    """r: daily excess returns. bench: excess returns for alpha."""
    r = r.fillna(0)
    lv = (1 + r).cumprod()
    o = dict(ann=round(float(np.expm1(np.log1p(r).mean() * 252)) * 100, 2), vol=round(float(r.std() * 252**0.5) * 100, 1),
             sharpe=round(float(r.mean() / r.std() * 252**0.5), 2) if r.std() else 0.0, dd=round(float((lv / lv.cummax().clip(lower=1) - 1).min()) * 100, 1))
    if bench is not None:
        x = bench.reindex(r.index).fillna(0).to_numpy()
        X = np.column_stack([np.ones(len(r)), x])
        b = np.linalg.lstsq(X, r.to_numpy(), rcond=None)[0]
        u = r.to_numpy() - X @ b
        # Newey-West, 5 lags: overlapping holdings
        S = (X * u[:, None]).T @ (X * u[:, None])
        for L in range(1, 6):
            G = (X[L:] * u[L:, None]).T @ (X[:-L] * u[:-L, None])
            S += (1 - L / 6) * (G + G.T)
        Xi = np.linalg.inv(X.T @ X)
        se = np.sqrt(np.diag(Xi @ S @ Xi))
        o.update(beta=round(float(b[1]), 2), alpha=round(float(b[0]) * 25200, 2), alpha_t=round(float(b[0] / se[0]), 2))
    return o
