# ruff: noqa: E501  (tables of figures)
"""masters-r05, point 2: rules on SPY, QQQ, IWM, DIA only, carried to the new cost by arithmetic.

Figures come from the records (at cost and at double cost); a Sharpe ratio is taken as linear in the
cost, which the records with a cost ladder confirm. No rule is run. "zero" is the ceiling: no cost
rule can lift a rule above it. New cost = H + M + F with M = H (page, version 2), averaged over the
window and the funds; before 2016 the cents are assumed.
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
FEE = [("2010-01-01", 18.4), ("2016-02-16", 21.8), ("2017-07-04", 23.1), ("2018-05-22", 13.0),
       ("2019-04-16", 20.7), ("2020-02-18", 22.1), ("2021-02-25", 5.1), ("2022-05-14", 22.9),
       ("2023-02-27", 8.0), ("2024-05-22", 27.8), ("2025-05-14", 0.0), ("2026-04-04", 20.6)]
CENTS = {"SPY": (.565, .685, .778), "QQQ": (.546, .750, .769), "IWM": (.528, .611, .574),
         "DIA": (1.074, 1.231, 1.167)}
MORNING = {"SPY": (.639, .972, 1.097), "QQQ": (.611, 1.083, 1.764), "IWM": (.722, 1.097, 1.042),
           "DIA": (1.472, 2.056, 2.917)}

# id, funds, window, bp charged a side, Sharpe at cost, at double (None: computed from turnover),
# turnover a year (sides x share of the account; None: not on record), volatility %, part of day
R = [
 ("intraday_band", "SPY QQQ", "2016-01-25", "2021-12-31", 1, .59, -.09, 331, None, "day"),
 ("intraday_band", "SPY QQQ", "2022-01-03", "2026-12-11", 1, .83, .30, 322, None, "day"),
 ("intraday_band after the paper", "SPY QQQ", "2024-05-01", "2026-12-11", 1, -.24, None, 319, 5.42, "day"),
 ("meanrev_etf_opt", "SPY QQQ IWM DIA", "2011-01-03", "2021-12-31", 2.5, .785, .651, None, None, "close"),
 ("meanrev_index_etf", "SPY QQQ IWM DIA", "2008-01-02", "2026-12-11", 2.5, .304, .111, None, None, "close"),
 ("meanrev_etf_opt_1540", "SPY QQQ", "2016-01-04", "2021-12-31", 2, .805, .710, None, None, "close"),
 ("index_reversal_live", "SPY QQQ", "2022-01-03", "2026-12-11", 2, .59, .50, None, None, "close"),
 ("index_reversal_live", "SPY QQQ", "2016-01-04", "2021-12-31", 2, .75, .64, None, None, "close"),
 ("vix_term_regime", "SPY", "2010-01-04", "2021-12-31", 5, .926, .810, None, None, "close"),
 ("vix_vrp_spy", "SPY", "2006-01-03", "2021-12-31", 5, .394, .378, None, None, "close"),
 ("vix_spike_spy", "SPY", "2005-01-03", "2021-12-31", 5, .058, .044, None, None, "close"),
 ("x_overnight_only SPY", "SPY", "2010-01-04", "2021-12-31", 2, -.056, None, 504, None, "night"),
 ("x_overnight_only QQQ", "QQQ", "2010-01-04", "2021-12-31", 2, .299, None, 504, None, "night"),
 ("x_overnight_only IWM", "IWM", "2010-01-04", "2021-12-31", 2, .302, None, 504, None, "night"),
 ("x_overnight_only DIA", "DIA", "2010-01-04", "2021-12-31", 2, -.050, None, 504, None, "night"),
 ("IN01 ref (weak close 15:40)", "SPY QQQ", "2016-02-01", "2021-12-31", 2, .73, .58, 61, None, "close"),
 ("IN08 B trend day", "SPY QQQ", "2016-02-01", "2021-12-31", 1, .30, .04, 109, None, "day"),
 ("IN14 A gap to noon", "SPY QQQ IWM DIA", "2016-02-01", "2021-12-31", 1, .49, .20, 127, None, "day"),
 ("IN14 B gap to the close", "SPY QQQ IWM DIA", "2016-02-01", "2021-12-31", 1, .66, .48, 127, None, "day"),
 ("IN14 C gap reclaimed", "SPY QQQ IWM DIA", "2016-02-01", "2021-12-31", 1, .02, -.05, 28, None, "day"),
 ("IN16 A fade to 15:00", "SPY QQQ IWM DIA", "2016-02-01", "2021-12-31", 1, -.79, -1.13, 140, None, "day"),
 ("IN16 B fade to the close", "SPY QQQ IWM DIA", "2016-02-01", "2021-12-31", 1, -.65, -.88, 140, None, "day"),
 ("IN16 C two-sided morning", "SPY QQQ IWM DIA", "2016-02-01", "2021-12-31", 1, -.73, -.84, 31, None, "day"),
 ("IN21 out from 11:00", "SPY QQQ", "2016-02-01", "2021-12-31", 1, .01, -.10, 45, None, "day"),
 ("IN21 out from 12:00", "SPY QQQ", "2016-02-01", "2021-12-31", 1, -.27, -.41, 53, None, "day"),
 ("IN21 out from 13:00", "SPY QQQ", "2016-02-01", "2021-12-31", 1, .19, .04, 55, None, "day"),
 ("IN34 from 11:30", "SPY QQQ IWM DIA", "2016-02-01", "2021-12-31", 1, .17, .06, 32, None, "day"),
 ("IN34 from 12:00", "SPY QQQ IWM DIA", "2016-02-01", "2021-12-31", 1, .50, .39, 31, None, "day"),
 ("IN34 from 12:30", "SPY QQQ IWM DIA", "2016-02-01", "2021-12-31", 1, .69, .56, 31, None, "day"),
 ("IN22 A night held, session left out after an up one, QQQ", "QQQ", "2010-01-04", "2021-12-31", 2, 1.11, None, 272, 16.7, "night"),
 ("IN22 B the same after a clear up one, QQQ", "QQQ", "2010-01-04", "2021-12-31", 2, 1.16, None, 156, 17.8, "night"),
 ("IN22 A SPY", "SPY", "2010-01-04", "2021-12-31", 2, .70, None, 277, 14.9, "night"),
 ("IN22 B SPY", "SPY", "2010-01-04", "2021-12-31", 2, .83, None, 151, 15.7, "night"),
 ("IN24 fear session", "SPY QQQ", "2010-01-04", "2021-12-31", 2, 1.01, .94, 48, None, "night"),
 ("IN24v exposure VIX/40", "SPY QQQ", "2010-01-04", "2021-12-31", 2, .89, .77, 62, None, "night"),
 ("IN42 washout, SPY", "SPY", "2010-01-04", "2021-12-31", 2, .66, None, None, None, "close"),
 ("BG01 plain dip in an uptrend, SPY", "SPY", "2001-01-02", "2021-12-31", 2, .65, .60, None, None, "close"),
 ("BG07 v1 put/call extremes, SPY", "SPY", "1996-10-01", "2019-10-04", 2, .22, .21, None, None, "close"),
 ("BG07 v3 put/call of shares, SPY", "SPY", "2004-11-01", "2019-10-04", 2, .34, .33, None, None, "close"),
 ("EA02 V1 steady swing, SPY", "SPY", "2006-08-01", "2021-12-31", 5, .668, .650, 6, None, "close"),
 ("EA02 V2 steady swing, QQQ", "QQQ", "2006-08-01", "2021-12-31", 5, .881, .865, 6.4, None, "close"),
 ("EA03 V1 trend, SPY", "SPY", "2006-07-03", "2021-12-31", 5, .671, .648, 5.6, None, "close"),
 ("EA03 V2 trend, QQQ", "QQQ", "2006-09-19", "2021-12-31", 5, .778, .757, 6.7, None, "close"),
 ("EA24 V1 SPY on credit", "SPY", "2007-09-06", "2021-12-31", 5, .611, .527, 18.4, None, "close"),
 ("EA24 plain SPY 50 days", "SPY", "2007-07-05", "2021-12-31", 5, .408, .327, 17.9, None, "close"),
 ("EA34 QQQ or SPY by ratio", "SPY QQQ", "1999-08-10", "2021-12-31", 5, .508, .483, 11.6, None, "close"),
 ("EA66 IWM or SPY", "SPY IWM", "2000-06-06", "2021-12-31", 5, .382, .362, 8.5, None, "close"),
]
ZERO = {"x_overnight_only SPY": .856, "x_overnight_only QQQ": 1.130, "x_overnight_only IWM": 1.067,
        "x_overnight_only DIA": .862}        # chart_sessions.csv, before cost


def prices() -> pd.DataFrame:
    out = {}
    for f in CENTS:
        d = pd.read_parquet(STORE / "ext/etf_daily/clean/daily.parquet",
                            filters=[("ticker", "==", f)])
        d = d.set_index("date") if "date" in d else d
        out[f] = d[["close", "adj_close"]]
    return pd.concat(out, axis=1).sort_index()


def cost(p: pd.DataFrame, fund: str, part: str, m: float | None = None) -> pd.DataFrame:
    """bp a side by day: H, M, F. ``m`` None: M = H, at least 0.1."""
    k = np.searchsorted([2021, 2024], p.index.year, side="right")
    late, early = np.array(CENTS[fund])[k], np.array(MORNING[fund])[k]
    share = {"day": .25, "night": .5, "close": 0.0}[part]      # share of the trading before 11:00
    h = 100 * (share * early + (1 - share) * late) / p[fund]["close"]
    fee = pd.Series(0.0, p.index)
    for day, rate in FEE:
        fee[p.index >= day] = rate
    f = (fee / 100 + 1.95e-4 / p[fund]["close"] * 1e4) / 2     # on sales, half the sides
    return pd.DataFrame({"H": h, "M": h.clip(lower=.1) if m is None else m, "F": f})


if __name__ == "__main__":
    p = prices()
    print("base cost a side, bp, mean of the year (H + M + F, trades at the close)")
    c = pd.DataFrame({f: cost(p, f, "close").sum(axis=1) for f in CENTS})
    print(c["2010":].groupby(c["2010":].index.year).mean().round(2).to_string())
    b3 = pd.read_csv(STORE / "ext/fx_rates/raw/fred/DTB3.csv", index_col=0, parse_dates=True).iloc[:, 0]
    bill = pd.to_numeric(b3, errors="coerce").reindex(p.index).ffill().shift(1) / 100 / 252
    rows = []
    for name, funds, a, b, bps, s1, s2, turn, vol, part in R:
        fs = funds.split()
        w = p[a:b]
        base = np.mean([cost(w, f, part).sum(axis=1).mean() for f in fs])
        if name in ZERO:
            s0 = ZERO[name]
        elif s2 is not None:
            s0 = 2 * s1 - s2
        elif vol:
            s0 = s1 + turn * bps / 100 / vol
        else:
            s0 = np.nan
        slope = (s0 - s1) / bps
        ret = w[[(f, "adj_close") for f in fs]].pct_change(fill_method=None).mean(axis=1)
        ret -= bill[a:b]
        held = ret.mean() / ret.std() * 252 ** .5
        rows.append([name, a[:4] + "-" + b[2:4], bps, turn, s0, s1, s1 - slope * bps, base,
                     s0 - slope * base, s0 - 2 * slope * base, held])
    t = pd.DataFrame(rows, columns=["rule", "years", "charged", "turnover", "zero", "at cost",
                                    "double", "new bp", "at new", "at 2x new", "held"])
    print(t.round(2).to_string(index=False))
    up = t[(t["at new"] > t.held) & (t["at cost"] <= t.held)]
    print("over the funds held at the new cost, not at the old:", list(up.rule + " " + up.years))
    up = t[(t.zero > t.held) & (t["at cost"] <= t.held)]
    print("the same at no cost at all:", list(up.rule + " " + up.years))
