# ruff: noqa: E501
"""pf_lt05 abroad with each country's OWN first-printed unemployment (fifth pass). Written BEFORE any return was computed (26 Dec 2026);
known at that point: coverage and the seasonality of the key (vint_data.py), nothing about returns.

Rule (the sceptic's frozen form, no refit, no variant): out = the index is under the mean of its level that day and the nine month ends
before AND the newest first-printed unemployment rate is above the mean of the first prints of the last twelve months (here the last
four QUARTERS, the newest included, because the source is quarterly). Quarters of the book on sessions 5, 10, 15 and the last; signal
through t-1, traded at the close of t; 10 bp per unit moved (20 beside); out = local cash. Comparisons on the same days: the plain
10-month trend, the turning point, the same average share held.
Release: only the month of the OECD issue is known; a value counts from the last day of the following month (vint_data.usable).
Data: the indices of set L (gates_abroad) that have an own key; from the later of 273 sessions of index history and the first usable key with four
quarters in a row, to 1999-03-31 (the last issue on file is November 1998; the next would have counted from that day). At least 1,000 sessions.
Cut fixed before looking: a country's key is SEASONAL if the share of keys "on" (prints from mid 1974) differs by 0.5 or more between
two calendar quarters of the newest print. Rates printed without seasonal adjustment make the frozen rule a winter rule there.
Control fixed before looking: the US market over the same span with the US first prints put through the same mill (quarter means of
the monthly first prints, issue in the middle month of the next quarter, same delay), beside the monthly key. If the coarse key loses the
US result, the data are too slow to judge other countries.
Evidence unit: calendar windows of three years, bootstrap over windows (gates_abroad). Reading fixed first: the key is worth something
abroad if, against the plain trend, the pooled gain per exposure OR the loss saved per fall has an interval above zero with the other not
clearly below. Published claim: largest losses with own data stay high in Germany, Canada and Japan."""

import check_turn as ct
import gates_abroad as ga
import lib
import lit
import numpy as np
import pandas as pd
import vint_data as vd
from stagger import stagger

LAST = pd.Timestamp("1999-03-31")
FORMS = ("trend", "turn", "own key")


def key_table(f):
    """One row per release day: newest quarter, on or off; NaN while the last four quarters known are not in a row."""
    out = []
    for a in sorted(f.available.unique()):
        k = f[f.available <= a].sort_values("quarter").iloc[-4:]
        good = len(k) == 4 and (k.quarter.iloc[-1] - k.quarter.iloc[0]).n == 3
        out.append((a, k.quarter.iloc[-1], float(k.value.iloc[-1] > k.value.mean()) if good else np.nan))
    return pd.DataFrame(out, columns=["available", "quarter", "on"]).set_index("available")


def daily(k, days):
    return k["on"].reindex(k.index.union(days)).ffill().reindex(days)


def seasonal(k):
    k = k[k.index >= "1974-06-01"].dropna()
    s = k["on"].groupby(k.quarter.dt.quarter).mean()
    return s, bool(s.max() - s.min() >= 0.5)


def states(r, on):
    under = lit.price_under(r)
    return {"trend": 1.0 - under.astype(float), "turn": ct.turn(r, "turn_out"), "own key": 1.0 - (under & (on == 1)).astype(float)}


def judge(name, r, rf, S, days, bps, extra):
    b, f = r.loc[days], rf.loc[days]
    fs = ga.falls(b)
    rows, day, fall = [], [], []
    for g, s in S.items():
        e = stagger(s).loc[days]
        o, net = lit.judge(b, f, e, bps)
        const = lib.blend(b, f, e.mean())
        rows.append({"country": name, "gate": g, "from": str(days[0].date()), "to": str(days[-1].date()), **extra, "falls": len(fs), "exits": int((e.diff() < 0).sum() / 4 + .5),
                     **{k: o[k] for k in ("plain_cagr", "plain_mdd", "cagr", "cagr_2x", "mdd", "const_cagr", "const_mdd", "gain", "t", "avg")}})
        day.append(pd.DataFrame({"country": name, "gate": g, "gain": (net - const) * 100, "growth": np.log1p(net) * 100, "e": e}))
        for hi, lo in fs:
            q = (b.index > hi) & (b.index <= lo)
            L = lambda x: float(np.log1p(x[q]).sum() * 100)  # noqa: E731, B023
            fall.append({"country": name, "gate": g, "high": hi, "low": lo, "held": L(b), "rule": L(net), "const": L(const)})
    return rows, day, fall


def wb(x, col, dates, scale):
    k = pd.DataFrame({"x": x[col].to_numpy(), "w": ga.window(dates)}).groupby("w").x.agg(["sum", "size"])
    return ga.boot(k["sum"] * scale, k["size"]), k


def short(b, k):
    return f"{b[0]:+.1f} ({b[1]:+.1f} to {b[2]:+.1f}), t {b[4]:.1f}, windows won {int((k['sum'] > 0).sum())} of {len(k)}"


def pool(label, rows, day, fall, log):
    print(f"\n=== {label}: {rows.country.nunique()} countries, {int(day[day.gate == 'trend'].shape[0])} country-days, falls {len(fall) // 3}")
    rows = rows.assign(loss_ok=rows.mdd > rows.const_mdd, gain_pos=rows.gain > 0)
    m = rows.groupby("gate")[["plain_cagr", "plain_mdd", "cagr", "cagr_2x", "mdd", "const_cagr", "const_mdd", "gain", "avg"]].mean()
    m[["loss_ok", "gain_pos"]] = rows.groupby("gate")[["loss_ok", "gain_pos"]].sum()
    print(m.round(3).to_string())
    fall = fall.assign(saved=fall["rule"] - fall["const"])
    say = lambda g, what, fig: (print(f"{g} | {what}: {fig}"), log.append({"idea": "pf_lt05_own", "variant": f"{g}: {what}", "book": label, "period": "to 1999-03", "figure": fig}))  # noqa: E731
    G, F = {g: day[day.gate == g] for g in FORMS}, {g: fall[fall.gate == g].reset_index(drop=True) for g in FORMS}
    for g in FORMS:
        say(g, "gain against the same share, points a year", short(*wb(G[g], "gain", G[g].index, 252)))
        if len(F[g]):
            say(g, "loss saved per fall against the same share, log points", short(*wb(F[g], "saved", F[g].low, 1)) + f"; falls won {int((F[g].saved > 0).sum())} of {len(F[g])}")
    for other in ("trend", "turn"):
        a, c = G["own key"], G[other]
        assert (a.index == c.index).all() and (a.country.to_numpy() == c.country.to_numpy()).all()
        d = pd.DataFrame({"gain": a.gain - c.gain, "growth": a.growth - c.growth})
        say(f"own key minus {other}", "gain per exposure", short(*wb(d, "gain", d.index, 252)))
        say(f"own key minus {other}", "growth", short(*wb(d, "growth", d.index, 252)))
        if len(F[other]):
            q = pd.DataFrame({"saved": F["own key"].saved - F[other].saved, "raw": F["own key"]["rule"] - F[other]["rule"]})
            say(f"own key minus {other}", "loss saved per fall against own share", short(*wb(q, "saved", F[other].low, 1)))
            say(f"own key minus {other}", "raw result in a fall", short(*wb(q, "raw", F[other].low, 1)))
        p = rows.pivot(index="country", columns="gate", values=["cagr", "mdd", "gain"])
        say(f"own key minus {other}", "countries better", f"growth {(p.cagr['own key'] > p.cagr[other]).sum()}, smaller loss {(p.mdd['own key'] > p.mdd[other] + 1e-9).sum()}, gain {(p.gain['own key'] > p.gain[other]).sum()} of {len(p)}")


def us_control(log):
    """Coarse and monthly US key on the US market, July 1974 to March 1999."""
    mk = lib.market()
    r = mk["mkt"][mk.index <= LAST]
    f = pd.read_parquet(lib.STORE / "ext/calendars/clean/first_releases.parquet")
    f = f[f.series == "UNRATE"].sort_values("period").drop_duplicates("period")
    q = pd.PeriodIndex(pd.to_datetime(f.period), freq="Q")
    g = f.groupby(q).value.agg(["mean", "size"])
    g = g[g["size"] == 3]
    issue = g.index.end_time.normalize() + pd.Timedelta(days=1) + pd.DateOffset(months=1)
    c = pd.DataFrame({"quarter": g.index, "value": g["mean"].to_numpy(), "available": vd.usable(pd.DatetimeIndex(issue))})
    c = c[c.available <= LAST]
    days = r.index[r.index >= "1974-07-01"]
    S = states(r, daily(key_table(c), r.index))
    S["monthly key"] = 1.0 - (lit.price_under(r) & (lit.unemployment(r.index[r.index >= "1960-06-01"]).reindex(r.index) == 1)).astype(float)
    S["coarse key"] = S.pop("own key")
    rows, day, fall = judge("US control", r, mk["rf"], S, days, 5, {"seasonal": False})
    fall = pd.DataFrame(fall)
    for x in rows:
        z = fall[fall.gate == x["gate"]]
        fig = f"cagr {x['cagr']:.3f}, mdd {x['mdd']:.2f}, gain {x['gain']:.2f} t {x['t']:.2f}, invested {x['avg']:.2f}, held {x['plain_cagr']:.3f} {x['plain_mdd']:.2f}, saved per fall {(z['rule'] - z['const']).mean():+.1f} ({len(z)} falls)"
        print("US control", x["gate"], fig)
        log.append({"idea": "pf_lt05_own", "variant": f"US control: {x['gate']}", "book": "US market", "period": "1974-07 to 1999-03", "figure": fig})


def lookahead(r, f):
    """Later returns and later issues replaced: exposures through T+1 must not change (decided through T-1 for T's close)."""
    T = r.index[len(r) * 2 // 3]
    z, g = r.copy(), f.copy()
    z[z.index >= T] = np.random.default_rng(1).normal(0, .02, (z.index >= T).sum())
    g.loc[g.available >= T, "value"] = 99 - g.value
    a, b = states(r, daily(key_table(f), r.index)), states(z, daily(key_table(g), r.index))
    n = r.index.get_loc(T)
    for k in a:
        assert stagger(a[k]).iloc[: n + 1].equals(stagger(b[k]).iloc[: n + 1]), k


def main():
    L = ga.local_set()
    rows, day, fall, log = [], [], [], []
    for c in vd.FILES:
        r, rf, _ = L[c]
        f = vd.first_prints(vd.vintages(c))
        k = key_table(f)
        r, rf = r[r.index <= LAST], rf[rf.index <= LAST]
        if len(r) <= ga.WARM:
            print("no index history before 1999:", c)
            continue
        on = daily(k, r.index)
        bad = on[on.isna()].index
        first = max(r.index[ga.WARM], bad[-1] + pd.Timedelta(days=1) if len(bad) else r.index[0])
        days = r.index[r.index >= first]
        if len(days) < 1000:
            print("too short:", c, len(days))
            continue
        lookahead(r, f)
        s, sea = seasonal(k)
        a, b, d = judge(c, r, rf, states(r, on), days, ga.BPS, {"seasonal": sea})
        rows, day, fall = rows + a, day + b, fall + d
        print(c, days[0].date(), len(days), "seasonal" if sea else "usable", "key on by quarter of the print", s.round(2).to_dict(), "| key on", round(on.loc[days].mean(), 2))
    rows, day, fall = pd.DataFrame(rows), pd.concat(day), pd.DataFrame(fall)
    rows.to_csv(lib.HERE / "vint_gate.csv", index=False, float_format="%.4f")
    print(rows.round(3).to_string(index=False))
    x = fall.pivot_table(index=["country", "high", "low", "held"], columns="gate", values="rule").round(0)
    print(x.to_string())
    log += [{"idea": "pf_lt05_own", "variant": f"{x.gate} quarters", "book": x.country, "period": f"{x['from']} {x['to']}", "figure": f"cagr {x.cagr:.3f}, mdd {x.mdd:.2f}, gain {x.gain:.2f} t {x.t:.2f}"} for _, x in rows.iterrows()]
    pool("all countries", rows, day, fall, log)
    sea = set(rows.country[rows.seasonal])
    for lab, keep in (("usable key", lambda z: ~z.country.isin(sea)), ("seasonal key", lambda z: z.country.isin(sea))):
        pool(lab, rows[keep(rows)], day[keep(day)], fall[keep(fall)], log)
    us_control(log)
    lib.log_trial(log)


if __name__ == "__main__":
    pd.set_option("display.width", 320)
    pd.set_option("display.max_columns", 60)
    pd.set_option("display.max_rows", 300)
    main()
