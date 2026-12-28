"""VO04-VO06, VO10, VO11: warnings and sizes for stocks and bonds."""

import numpy as np
import pandas as pd
from lib import funds, held, indices, log, report, rf, run, stats

r = funds()
x = indices(r.index)
cash = rf(r.index)


def pct(s, n):
    """Percentile of today's value among the last n values (today included)."""
    return s.rolling(n, min_periods=n).rank(pct=True)


def one(idea, v, weights, start, bench="SPY", spread=0.015):
    w = held(weights).loc[start:]
    borrow = (w.sum(axis=1) - 1).clip(lower=0) * spread / 252
    net = run(w, r, cash, start=start) - borrow
    mean = w.fillna(0).mean()
    const = run(
        held(pd.DataFrame({c: float(mean[c]) for c in w}, index=r.index)), r, cash, start=start
    )
    const = const - (mean.sum() - 1 if mean.sum() > 1 else 0) * spread / 252
    c2 = run(w, r, cash, 2, start) - borrow
    s = stats(const, cash)
    return report(
        idea,
        v,
        net,
        cash,
        r[bench],
        w,
        {
            "const_cagr": s["cagr"],
            "const_sr": s["sr"],
            "const_dd": s["dd"],
            "sr_2x": stats(c2, cash)["sr"],
        },
    )


def sw(on, col="SPY"):
    return on.astype(float).to_frame(col)


vv = x.VVIX.ffill(limit=3)
rise = vv - vv.shift(5)
sk = x.SKEW.ffill(limit=3).rolling(21).mean()
p_vv, p_sk = pct(vv, 252), pct(sk, 1260)
rows = [
    one("VO04", "v1 out above 80th", sw(~(p_vv > 0.8)), "2007-10-01"),
    one("VO04", "v2 out above 90th", sw(~(p_vv > 0.9)), "2007-10-01"),
    one(
        "VO04",
        "v3 out on 5-day rise > 2 sd",
        sw(~(rise > 2 * rise.rolling(252).std())),
        "2007-10-01",
    ),
    one("VO05", "v1 half above 80th", sw(1 - 0.5 * (p_sk > 0.8)), "1995-06-01"),
    one("VO05", "v2 half above 90th", sw(1 - 0.5 * (p_sk > 0.9)), "1995-06-01"),
    one("VO05", "v3 half below 20th", sw(1 - 0.5 * (p_sk < 0.2)), "1995-06-01"),
]

tl = x.VXTLT.ffill(limit=3)
p_tl = pct(tl, 252)
calm = ~(p_tl > 0.8)
rows += [
    one("VO10", "v1 SPY out", sw(calm), "2005-03-01"),
    one("VO10", "v2 TLT out", sw(calm, "TLT"), "2005-03-01", bench="TLT"),
    one(
        "VO10",
        "v3 half SPY half TLT out",
        pd.DataFrame({"SPY": 0.5 * calm, "TLT": 0.5 * calm}),
        "2005-03-01",
    ),
]
p_co = pct(x.COR3M.ffill(limit=3), 252)
rows += [
    one("VO11", "v1 half above 80th", sw(1 - 0.5 * (p_co > 0.8)), "2007-02-01"),
    one("VO11", "v2 half above 90th", sw(1 - 0.5 * (p_co > 0.9)), "2007-02-01"),
    one("VO11", "v3 half below 20th", sw(1 - 0.5 * (p_co < 0.2)), "2007-02-01"),
]

# variance risk premium as a size, month ends
lr = np.log1p(r.SPY)
vrp = (x.VIX / 100) ** 2 / 12 - (lr**2).rolling(21).sum()
me = pd.Series(r.index, r.index).groupby(r.index.to_period("M")).max()
me = me[me < pd.Timestamp("2021-12-31")]


def monthly(s):
    return s.reindex(me.values).reindex(r.index).ffill()


m = vrp.reindex(me.values).dropna()
above = (m > m.expanding(36).median()).map({True: 1.5, False: 0.5})
rank = 2 * m.expanding(36).rank(pct=True)
q = vrp.rolling(63).mean().reindex(me.values[me.dt.month.isin([3, 6, 9, 12]).values]).dropna()
qa = (q > q.expanding(12).median()).map({True: 1.5, False: 0.5})
for v, s, first in (
    ("v1 median 1.5/0.5", above, m.index[36]),
    ("v2 2 x percentile", rank, m.index[36]),
    ("v3 quarterly 1.5/0.5", qa, q.index[12]),
):
    rows.append(one("VO06", v, monthly(s).to_frame("SPY"), first + pd.Timedelta(days=5)))
log(rows, "vo_warnings")
print(
    pd.DataFrame(rows)[
        ["idea", "variant", "cagr", "const_cagr", "const_sr", "const_dd", "sr_2x", "from"]
    ]
    .round(3)
    .to_string(index=False)
)
