"""VO01-VO03: short volatility gated by the term structure, sized sleeves, long-volatility cover."""

import pandas as pd
from lib import funds, held, indices, log, report, rf, run, stats, svxy_const, without

r = funds()
x = indices(r.index)
cash = rf(r.index)
ratio = x.VIX / x.VIX3M
short_gate = x.VIX9D / x.VIX
S = "2011-10-07"  # first days of SVXY plus the lag
gates = {
    "v1 ratio<1": ratio < 1.0,
    "v2 ratio<0.9": ratio < 0.9,
    "v3 ratio<1 and 9d<1": (ratio < 1.0) & (short_gate < 1),
}
series = {
    "as traded": r.SVXY,
    "-0.5x throughout": svxy_const(r.SVXY, 0.5),
    "-1x throughout": svxy_const(r.SVXY, 1.0),
}
spy_w = lambda v: pd.DataFrame({"SPY": v}, index=r.index, dtype=float)  # noqa: E731

rows = []
for sname, s in series.items():
    rr = r.assign(SVXY=s)
    always = held(pd.DataFrame({"SVXY": 1.0}, index=r.index))
    rows.append(
        report(
            "VO01",
            f"plain: always held, {sname}",
            run(always, rr, cash, start=S),
            cash,
            r.SPY,
            always,
        )
    )
    for g, on in gates.items():
        w = held(on.astype(float).to_frame("SVXY"))
        net = run(w, rr, cash, start=S)
        const = held(pd.DataFrame({"SVXY": w.loc[S:, "SVXY"].mean()}, index=r.index))
        c = run(const, rr, cash, start=S)
        rows.append(
            report(
                "VO01",
                f"{g}, {sname}",
                net,
                cash,
                r.SPY,
                w,
                {
                    "const_sr": stats(c, cash)["sr"],
                    "const_dd": stats(c, cash)["dd"],
                    "sr_2x": stats(run(w, rr, cash, 2, S), cash)["sr"],
                    "feb2018": (1 + net["2018-02-01":"2018-02-28"]).prod() - 1,
                    "mar2020": (1 + net["2020-02-20":"2020-03-31"]).prod() - 1,
                    "worst_day": net.min(),
                    "worst_date": str(net.idxmin().date()),
                },
            )
        )
log(rows, "vo01")
d = pd.DataFrame(rows)
print(
    d[["variant", "const_sr", "const_dd", "sr_2x", "feb2018", "mar2020", "worst_day", "worst_date"]]
    .dropna()
    .round(3)
    .to_string(index=False)
)

rows = []
gate = gates["v1 ratio<1"].astype(float)
one = gates["v1 ratio<1"] * 0 + 1
for sname in ("as traded", "-0.5x throughout"):
    rr = r.assign(SVXY=series[sname])
    for v, spy, sl in (
        ("v1 95 SPY + 5 SVXY", 0.95, 0.05),
        ("v2 90 SPY + 10 SVXY", 0.90, 0.10),
        ("v3 bills + 10 SVXY", 0.0, 0.10),
    ):
        w = held(pd.DataFrame({"SPY": spy * one, "SVXY": sl * gate}))
        net = run(w, rr, cash, start=S)
        rows.append(
            report(
                "VO02",
                f"{v}, {sname}",
                net,
                cash,
                r.SPY,
                w,
                {"feb2018": (1 + net["2018-02-01":"2018-02-28"]).prod() - 1},
            )
        )
log(rows, "vo02")
print(
    pd.DataFrame(rows)[["variant", "same_vol_cagr", "same_vol_dd", "feb2018", "beta"]]
    .round(3)
    .to_string(index=False)
)

rows = []
V = "2011-01-07"
inv = (ratio > 1.0).astype(float)
cover = {
    "v1 90 SPY + 10 VIXY while inverted": {"SPY": 0.90 + 0 * inv, "VIXY": 0.10 * inv},
    "v2 95 SPY + 5 VIXY always": {"SPY": 0.95 * one, "VIXY": 0.05 * one},
    "v3 90 SPY + 10 VIXM always": {"SPY": 0.90 * one, "VIXM": 0.10 * one},
}
for v, wdict in cover.items():
    w = held(pd.DataFrame(wdict))
    net = run(w, r, cash, start=V)
    s = stats(net, cash)
    # less stock instead: constant SPY share at the same volatility; SPY halved on the same signal
    k = (net - cash.loc[V:]).std() / (r.SPY - cash).loc[V:].std()
    less = run(held(spy_w(k)), r, cash, start=V)
    halved = run(held(spy_w(1 - 0.5 * inv)), r, cash, start=V)
    extra = {}
    for tag, q in (("less", less), ("halved", halved)):
        extra |= {f"{tag}_{n}": val for n, val in stats(q, cash).items()}
        extra[f"{tag}_x0320_cagr"] = stats(without(q, "2020-03"), cash)["cagr"]
    extra |= {
        "x0320_cagr": stats(without(net, "2020-03"), cash)["cagr"],
        "share": k,
        "x0218_cagr": stats(without(net, "2018-02"), cash)["cagr"],
        "cagr_2x": stats(run(w, r, cash, 2, V), cash)["cagr"],
    }
    rows.append(report("VO03", v, net, cash, r.SPY, w, extra))
    print(
        v,
        {n: (round(v_, 3) if not isinstance(v_, str) else v_) for n, v_ in extra.items()},
        "rule",
        round(s["cagr"], 3),
    )
log(rows, "vo03")
