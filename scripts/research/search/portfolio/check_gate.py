# ruff: noqa: E501, B023
"""Second look at the unemployment-gated filter (lt05 U1), checks fixed first: every decision day (20 sessions and the
last), quarters on sessions 5, 10, 15 and last, one more day of delay, the gain without 2008, the separate spells out of
the market, and the two-part book. Development only."""

import check_turn as ct
import lib
import lit
import pandas as pd
import screen_risk as sr
from stagger import mix, stagger

mk = lib.market()
n5, s5 = lit.desk()
half = pd.concat([n5, s5], axis=1, sort=True).loc["2008-03-03":lit.END].mean(axis=1)
spy = lib.fund("SPY")
u = lit.unemployment(mk.index[mk.index >= "1960-06-01"]).dropna()
books = {"market": (mk["mkt"], mk["mkt"], 5), "W": (lit.winners(), mk["mkt"], 10), "N5": (n5, lib.fund("QQQ"), 5),
         "S5": (s5, spy, 5), "half": (half, spy, 5)}
rows, trials = [], []
for tag, (b, idx, bps) in books.items():
    under = lit.price_under(idx)
    sig = 1.0 - (under & (u.reindex(idx.index).ffill() == 1)).astype(float)
    days = b.index[b.index >= u.index[0] + pd.Timedelta(days=40)].intersection(under.index)
    bb, rf = b.loc[days], lib.tbill(days)
    fit = lambda e: e.reindex(b.index).fillna(1.0).loc[days]  # noqa: E731
    forms = {f"day {k}": fit(sr.monthly(sig, 1.0) if k == 0 else ct.phase(sig, k, 1.0)) for k in (*range(1, 21), 0)}
    forms["quarters"] = fit(stagger(sig))
    forms["month end, lag 2"] = fit(sr.monthly(sig.shift(1).fillna(1.0), 1.0))
    out = {}
    for name, e in forms.items():
        res, r = lit.judge(bb, rf, e, bps)
        d = r - lib.blend(bb, rf, e.mean())
        res["gain_ex2008"] = d[d.index.year != 2008].mean() * 25200
        out[name] = res
        trials.append({"idea": "pf_lt05_check", "variant": name, "book": tag, "period": lit.span(bb),
                       "figure": f"cagr {res['cagr']:.3f}, mdd {res['mdd']:.2f}, gain {res['gain']:.2f}"})
    x = pd.DataFrame([v for k, v in out.items() if k.startswith("day")])
    rows.append({"book": tag, "what": "21 decision days", "cagr": x.cagr.median(), "cagr_lo": x.cagr.min(), "cagr_hi": x.cagr.max(),
                 "mdd": x.mdd.median(), "mdd_worst": x.mdd.min(), "gain": x.gain.median(), "gain_lo": x.gain.min(), "gain_hi": x.gain.max(),
                 "days_positive": int((x.gain > 0).sum()), "owner_days": int(x.owner.sum())})
    for name in ("day 0", "quarters", "month end, lag 2"):
        o = out[name]
        rows.append({"book": tag, "what": name, **{k: o[k] for k in ("cagr", "mdd", "gain", "t", "gain_ex2008", "plain_cagr", "plain_mdd", "const_mdd", "owner", "avg", "sharpe", "plain_sharpe")}})
    e = forms["day 0"]
    d = bb.where(e < 0.5, 0) - rf.where(e < 0.5, 0)
    spell = (e.diff().abs() > 0.5).cumsum()[e < 0.5]
    g = d[e < 0.5].groupby(spell)
    print(tag, "spells out:", " | ".join(f"{s.index[0]:%Y-%m}..{s.index[-1]:%Y-%m} book-less-bills {((1 + s).prod() - 1) * 100:+.0f}%" for _, s in g))
d = pd.DataFrame(rows)
d.to_csv(lib.HERE / "lt05_check.csv", index=False, float_format="%.4f")
pd.set_option("display.width", 300)
pd.set_option("display.max_columns", 40)
print(d.round(3).to_string(index=False))
# two-part book, existing calm half, 2008-2018
calm = lit.calm_half()
h, idx, _ = half.loc[:"2018-12-31"], spy, 5
rf = lib.tbill(h.index)
under = lit.price_under(idx)
sig = 1.0 - (under & (u.reindex(idx.index).ffill() == 1)).astype(float)
for name, e in (("month end", sr.monthly(sig, 1.0)), ("quarters", stagger(sig))):
    e = e.reindex(h.index).fillna(1.0)
    r = mix(lit.run(h, rf, e, 5), calm)
    s = lib.summary(r, rf.loc[r.index])
    print("two-part", name, {k: round(v, 3) for k, v in s.items()})
    trials.append({"idea": "pf_lt05_check", "variant": name, "book": "two part", "period": lit.span(r), "figure": f"cagr {s['cagr']:.3f}, mdd {s['mdd']:.2f}"})
lib.log_trial(trials)
