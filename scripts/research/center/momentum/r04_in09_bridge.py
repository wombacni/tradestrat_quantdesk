# ruff: noqa: E501
"""momentum-r04, after the run and for the write-up only: from the trade of IN09 to that of the gate, one step at a time.

IN09 (26 December 2026): QQQ, IWM, SMH, XBI, move to 15:30 over one standard deviation of 20 days, 15:30 to 15:55, no hedge.
Gate: SOXL's member shares, SOXX over 2% by 15:40, 15:41 to the official close, less 1.2 QQQ. Decides nothing. Open years only.
Mean by day, bp before costs, in the direction of the move. Statistics only.
"""
import csv
import datetime as dt
import sys

import numpy as np
import pandas as pd
import r04_gate_run as g

SPAN = {"2016 to Aug 2019": ("2016-01-04", "2019-08-31"), "2020 to 2021": ("2020-01-02", "2021-12-31")}


def line(bars, daily, days):
    """prices at 15:30, 15:40, 15:41, 15:55 and the official close, and the last close"""
    m, d = bars.index.hour * 60 + bars.index.minute, bars.index.normalize()
    k = d.isin(days)
    b, m, d = bars[k], m[k], d[k]

    def first(a):
        j = (m >= a) & (m < a + 5)
        return b.open[j].groupby(d[j]).first()

    q = daily.set_index("date").sort_index()
    o = pd.DataFrame({"p1530": b.close[m < 930].groupby(d[m < 930]).last(), "p1540": b.close[m < 940].groupby(d[m < 940]).last(), "e1530": first(930), "e1541": first(941), "x1555": first(955)})
    o["x"], o["prev"] = q.closeunadj, q.close.shift() * q.closeunadj / q.close
    o["sd"] = q.closeadj.pct_change(fill_method=None).rolling(20).std().shift()
    return o


def bp(o, a, b):
    return 1e4 * np.log(o[b] / o[a])


def main(log):
    cfg, src = g.settings(), g.Store()
    a, b = "2016-01-04", "2021-12-31"
    days = src.days(a, b)
    f = ["QQQ", "IWM", "SMH", "XBI", "SOXX"]
    fd = {k: x for k, x in src.daily(f, "funds", "2015-11-15", b).groupby("ticker")}
    F = {s: line(src.bars(s, a, b), fd[s], days) for s in f}
    ev = F["SOXX"].p1540 / F["SOXX"].prev - 1
    ev = ev[ev.abs() > cfg["event"]["move_over"]]
    q = F["QQQ"]
    out = {}

    def old(names, x):
        r = {}
        for s in names:
            o = F[s]
            mv = o.p1530 / o.prev - 1
            on = mv.abs() > o.sd
            r[s] = (np.sign(mv) * bp(o, "e1530", x))[on]
        return pd.DataFrame(r).mean(axis=1).dropna()

    out["1 IN09 as it was: four funds, 15:30 to 15:55"] = old(["QQQ", "IWM", "SMH", "XBI"], "x1555")
    out["2 the same, SMH alone"] = old(["SMH"], "x1555")
    out["3 SMH alone, to the official close"] = old(["SMH"], "x")
    s = np.sign(ev)
    X = F["SOXX"].reindex(ev.index)
    Q = q.reindex(ev.index)
    out["4 SOXX over 2% at 15:40, SOXX itself, 15:41 to 15:55"] = s * bp(X, "e1541", "x1555")
    out["5 the same, to the official close"] = s * bp(X, "e1541", "x")
    out["6 the same, less 1.2 QQQ"] = s * (bp(X, "e1541", "x") - 1.2 * bp(Q, "e1541", "x"))
    # members, as in the run
    late, early = g.case_table(src, cfg), g.case_table(src, cfg, early=True)
    C = pd.concat([early["cases"], late["cases"]])
    D = {k: x for k, x in src.daily(set(C.share), "stocks", "2015-11-15", b).groupby("ticker")}
    P = []
    for n, c in C.groupby("share"):
        o = line(src.bars(n, a, b), D[n], days)
        P.append(pd.DataFrame({"date": c.date.values, "w": c.w.values, "early": bp(o, "e1541", "x1555").reindex(c.date).values, "last": bp(o, "x1555", "x").reindex(c.date).values, "r": c.r.values}))
    P = pd.concat(P)
    sg = P.date.map(s)
    eq = P.groupby("date")
    out["7 members alike, less 1.2 QQQ, 15:41 to 15:55"] = s * (eq.early.mean() - 1.2 * bp(Q, "e1541", "x1555"))
    out["8 members alike, less 1.2 QQQ, 15:55 to the official close"] = s * (eq["last"].mean() - 1.2 * bp(Q, "x1555", "x"))
    out["9 the gate: 7 and 8 together"] = s * (eq.r.mean() - 1.2 * bp(Q, "e1541", "x"))
    vw = (P.r * P.w).groupby(P.date).sum() / P.w.groupby(P.date).sum()
    out["10 the gate with members by index weight"] = s * (vw - 1.2 * bp(Q, "e1541", "x"))
    assert sg.notna().all()
    rows, now = [], dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    for lab, y in out.items():
        y = y.dropna()
        t = f"{lab:62s}"
        for sp, (u, v) in SPAN.items():
            r = g.mean_line(y[(y.index >= u) & (y.index <= v)])
            t += f"  {sp}: {r['value']:+5.1f} (error {r['error']:.1f}, t {r['t']:+.1f}, {r['days']} days)"
            rows.append(dict(zip(g.COLUMNS, [now, "momentum-r04", "lead", "mo_semis_close", lab, "alpaca_minutes, sharadar, sec_nport_holdings", " to ".join((u, v)), "check", g.show(r), "after the run: steps from IN09 to the gate; decides nothing"], strict=True)))
        print(t)
    if log:
        with open(g.TRIALS, "a", newline="") as h:
            csv.DictWriter(h, g.COLUMNS, lineterminator="\n").writerows(rows)


if __name__ == "__main__":
    main("--log" in sys.argv)
