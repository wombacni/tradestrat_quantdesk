# ruff: noqa: E501
"""Step 3: how fast is the cover? Day by day (scratch only, no series in the repository) and one line per fall.
After the main look, marked so: real contracts to 2010 and the fund (16:00 prices) from 2011, in one line."""

import numpy as np
import p2_lib as p
import pandas as pd
from p2_main import ONE, A, b, fmt, g, on

r, part = p.book(0.9 * ONE, 0.1 * on, A)
less = b(0.9 * ONE, 0 * ONE)
pair = b(0.9 * g, 0.1 * on)
fund = p.fund_book(0.1 * on, "2011-01-07")
T = pd.DataFrame(
    {
        "spy": p.SPY,
        "ratio": p.X.VIX / p.X.VIX3M,
        "bought": on,
        "earns": on.shift(),
        "cover": p.COVER,
        "gate": g.shift(),
        "part": part,
        "rule": r,
        "less": less,
        "pair": pair,
        "fund": p.R.VIXY,
    }
).loc[A:]
WIN = {
    "Aug 2007": ("2007-07-01", "2007-08-31"),
    "Jan 2008": ("2007-12-01", "2008-03-31"),
    "autumn 2008": ("2008-08-01", "2008-12-31"),
    "May 2010": ("2010-04-15", "2010-07-31"),
    "Aug 2011": ("2011-07-01", "2011-10-31"),
    "Aug 2015": ("2015-07-15", "2015-10-31"),
    "Feb 2018": ("2018-01-15", "2018-04-30"),
    "Dec 2018": ("2018-09-15", "2019-01-31"),
    "Mar 2020": ("2020-02-01", "2020-05-15"),
}
rows = []
out = p.v.SCR / "p2_timeline.txt"
out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w") as f:
    for n, (a, z) in WIN.items():
        w = T.loc[a:z].copy()
        lev = (1 + w.spy).cumprod()
        low = lev.idxmin()
        top = lev.loc[:low].idxmax()
        fall = lambda s, a0=top, z0=low, w=w: (1 + w[s].loc[a0:z0].iloc[1:]).prod() - 1  # noqa: E731
        q = w.loc[top:]
        sig = q.index[(q.ratio > 1).to_numpy()]
        buy = q.index[(q.bought > 0).to_numpy()]
        s1, b1 = (sig[0] if len(sig) else None), (buy[0] if len(buy) else None)
        w["cum"] = lev / lev[top] - 1
        w["cumpart"] = w.part.loc[top:].iloc[1:].cumsum()
        w[
            ["cum", "ratio", "bought", "earns", "spy", "cover", "fund", "part", "cumpart", "gate"]
        ].round(4).to_string(f)
        f.write(f"\n{n}\n\n")
        at = float(lev[b1] / lev[top] - 1) if b1 is not None else np.nan
        x = {
            "fall": n,
            "top": top.date(),
            "low": low.date(),
            "spy": fall("spy"),
            "signal": s1 and s1.date(),
            "bought": b1 and b1.date(),
            "spy_when_bought": at,
            "less": fall("less"),
            "rule": fall("rule"),
            "pair": fall("pair"),
            "cover_to_low": float(w.cumpart[low]),
            "cover_to_end": float(w.cumpart.iloc[-1]),
            "on_days_top_to_low": f"{int(w.earns.loc[top:low].iloc[1:].sum())} of {len(w.loc[top:low]) - 1}",
        }
        rows.append(x)
        p.log(
            f"timeline {n}",
            f"{a} to {z}",
            "; ".join(
                f"{k} {v:.1%}" if isinstance(v, float) else f"{k} {v}"
                for k, v in x.items()
                if k != "fall"
            ),
        )
t = pd.DataFrame(rows)
t.round(4).to_csv(p.HERE / "p2_timeline.csv", index=False)
print(t.round(3).to_string(index=False))

print("\nAFTER THE LOOK: contracts to 2010, fund from 2011")
h = pd.concat([r.loc[:"2011-01-06"], fund])
k = (h - p.RF.loc[A:]).std() / (p.SPY.loc[A:] - p.RF.loc[A:]).std()
vol = p.RF.loc[A:] + k * (p.SPY - p.RF).loc[A:]
o = p.owner(h, p.SPY.loc[A:])
al = p.v.nw_alpha(h - p.RF.loc[A:], (p.SPY - p.RF).loc[A:])
for tag, base in (("less 90/10", less), (f"less at the rule's volatility ({k:.0%} stocks)", vol)):
    m = p.month_boot(h, base)
    fig = f"{fmt(p.line(h))}; against {tag} {m['diff']:+.2%} [{m['lo']:+.2%}, {m['hi']:+.2%}] t {m['t']:.2f}; alpha {al[0]:.2%} t {al[2]:.2f}; owner both {o[0]:.0%} growth {o[1]:.0%} loss {o[2]:.0%}"
    print(fig)
    p.log(
        f"after the look: contracts to 2010, fund from 2011, against {tag}",
        "2006-08 to 2021-12",
        fig,
    )
d = np.log1p(h) - np.log1p(less)
for a, z in (("2008-09-10", "2009-04-01"), ("2020-01-28", "2020-04-27")):
    d.loc[a:z] = 0.0
fig = f"without the two best episodes {d.mean() * 252:+.2%} a year"
print(fig)
p.log("after the look: the same", "2006-08 to 2021-12", fig)
for a, z in ((A, "2010-12-31"), ("2011-01-07", "2021-12-31")):
    e = p.RF.loc[a:z]
    x = p.v.nw_alpha(r.loc[a:z] - e, p.SPY.loc[a:z] - e)
    fig = f"alpha of the rule on contracts {x[0]:+.2%} (t {x[2]:.2f}), beta {x[1]:.2f}"
    print(a, fig)
    p.log("alpha by period", f"{a} to {z}", fig)
hold = on.shift().loc[A:].fillna(0)
ep = p.spells(hold, 21)
print(
    "episodes a year",
    {y: sum(1 for a, _ in ep if a.year == y) for y in range(2006, 2022)},
    "held share by year",
    hold.groupby(hold.index.year).mean().round(2).to_dict(),
)
gate_out = g.shift().loc[A:]
print(
    "gate under 100% by year",
    (gate_out < 1).groupby(gate_out.index.year).mean().round(2).loc[lambda s: s > 0].to_dict(),
)
print(
    "cover held while gate at 50% or less",
    int(((hold > 0) & (gate_out <= 0.5)).sum()),
    "of",
    int(hold.sum()),
)
pp = np.log1p(pair) - np.log1p(b(0.9 * g, 0 * ONE))
print("pair: gain of the cover by year", pp.groupby(pp.index.year).sum().round(3).to_dict())
print("pair falls over 12%", {n: round(x["pair"], 3) for n, x in zip(t.fall, rows, strict=True)})
