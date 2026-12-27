"""Checks of VO01 v2 and VO03 v1: other lines, one more day of delay, years. Run after s01."""

import pandas as pd
from lib import funds, held, indices, log, report, rf, run, stats, svxy_const, without

r = funds()
x = indices(r.index)
cash = rf(r.index)
ratio = x.VIX / x.VIX3M
rows = []
for sname, s in (("as traded", r.SVXY), ("-0.5x throughout", svxy_const(r.SVXY, 0.5))):
    for line, extra in ((0.85, 0), (0.88, 0), (0.92, 0), (0.95, 0), (0.90, 1), (1.0, 1)):
        w = held((ratio < line).astype(float).to_frame("SVXY")).shift(extra)
        net = run(w, r.assign(SVXY=s), cash, start="2011-10-07")
        rows.append(
            report(
                "VO01",
                f"check ratio<{line} delay+{extra}, {sname}",
                net,
                cash,
                r.SPY,
                w,
                {"feb2018": (1 + net["2018-02-01":"2018-02-28"]).prod() - 1},
            )
        )
log(rows, "vo01_checks")
print(pd.DataFrame(rows)[["variant", "feb2018"]].round(3).to_string(index=False))

rows = []
for line, extra in ((0.95, 0), (1.05, 0), (1.0, 1), (1.0, -1)):
    inv = (ratio > line).astype(float)
    w = held(pd.DataFrame({"SPY": 0.9 + 0 * inv, "VIXY": 0.1 * inv})).shift(extra)
    net = run(w, r, cash, start="2011-01-07")
    k = (net - cash.loc["2011-01-07":]).std() / (r.SPY - cash).loc["2011-01-07":].std()
    less = run(held(pd.DataFrame({"SPY": k}, index=r.index)), r, cash, start="2011-01-07")
    rows.append(
        report(
            "VO03",
            f"check ratio>{line} delay+{extra}",
            net,
            cash,
            r.SPY,
            w,
            {"less_cagr": stats(less, cash)["cagr"]},
        )
    )
log(rows, "vo03_checks")
inv = (ratio > 1.0).astype(float)
net = run(
    held(pd.DataFrame({"SPY": 0.9 + 0 * inv, "VIXY": 0.1 * inv})), r, cash, start="2011-01-07"
)
k = (net - cash.loc["2011-01-07":]).std() / (r.SPY - cash).loc["2011-01-07":].std()
less = run(held(pd.DataFrame({"SPY": k}, index=r.index)), r, cash, start="2011-01-07")
y = pd.DataFrame({"cover": net, "less": less}).resample("YE").apply(lambda q: (1 + q).prod() - 1)
y["diff"] = y.cover - y["less"]
y.round(4).to_csv("vo03_years.csv")
print(y.round(3).to_string())
for m in ("2020-03", "2018-02"):
    print(
        "without",
        m,
        {n: stats(without(q, m), cash)["sr"] for n, q in (("cover", net), ("less", less))},
    )
d = without(without(net, "2020-03"), "2020-02") - without(without(less, "2020-03"), "2020-02")
print(
    "mean diff a year, all / without Feb-Mar 2020:",
    round((net - less).mean() * 252, 4),
    round(d.mean() * 252, 4),
)
