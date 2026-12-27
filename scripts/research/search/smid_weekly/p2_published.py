# ruff: noqa: E501
"""Second pass, steps 2 and 3: winners less their own size group and less the market in the published size-by-momentum
portfolios, by size fifth, period and region, gross and net. Form fixed in p2_plan.yaml. Writes p2_published.csv (statistics only)."""

import numpy as np
import pandas as pd
import yaml
from lib import END, STORE, log
from p2_bridge import OUT, fifth, fr

PLAN = yaml.safe_load(open(__file__.replace("p2_published.py", "p2_plan.yaml")))
COST = PLAN["cost_bp_a_side"]
PER = {"us": [("1927", "1962"), ("1963", "1993"), ("1994", "2009"), ("2010", "2021"), ("2010", "2016")], "x": [("1990", "2009"), ("2010", "2021")]}
REG = {"us": "", "europe": "europe_", "japan": "japan_", "asia_pacific": "asia_pacific_ex_japan_", "north_america": "north_america_"}


def boot(x, runs=5000, seed=1):
    """Yearly mean in points, larger error, wider 95% range over month blocks of 1 and 3."""
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    n, se, lo, hi = len(x), 0, 0, 0
    m = x.mean() * 1200
    for b in (1, 3):
        i = (rng.integers(0, n, (runs, -(-n // b)))[..., None] + np.arange(b)).reshape(runs, -1)[:, :n] % n
        z = x[i].mean(1) * 1200
        if z.std(ddof=1) > se:
            se, (lo, hi) = z.std(ddof=1), np.percentile(z, [2.5, 97.5])
    return m, m / se, lo, hi, se


def cost(reg, y0, k):
    return COST["regions"][k - 1] if reg != "us" else COST[{"1927": "1927-1962", "1963": "1963-1993", "1994": "1994-2009"}.get(y0, "2010-2021")][k - 1]


def load(reg):
    p = REG[reg] + "25_portfolios_me_prior_12_2__"
    n, s = fr(p + "n_firms_monthly"), fr(p + "avg_firm_size_monthly")
    out = {}
    for h in ("vw", "ew"):
        r = fr(p + f"{h}_returns_monthly")
        for k in range(1, 6):
            c = fifth(k)
            w = (n[c] * (s[c] if h == "vw" else 1)).where(r[c].notna())
            out[h, k] = pd.DataFrame({"win": r[c[-1]], "group": (r[c] * w).sum(axis=1) / w.sum(axis=1)}).dropna()
    f = fr("f-f_research_data_factors__factors_monthly" if reg == "us" else REG[reg] + "3_factors__factors_monthly")
    return out, f["Mkt-RF"] + f["RF"], f["RF"], n


def main():
    turn = pd.read_csv(OUT / "p2_turnover.csv").set_index(["weights", "fifth"])["turnover"]
    rows = []
    for reg in REG:
        t, mkt, rf, n = load(reg)
        for h in ("vw", "ew"):
            for a, b in PER["us" if reg == "us" else "x"]:
                adv = {}
                for k in range(1, 6):
                    x = t[h, k].loc[a:b]
                    d = x["win"] - x["group"]
                    adv[k] = d
                    m, tt, lo, hi, se = boot(d)
                    q = x["win"] - mkt.reindex(x.index)
                    mm, mt, mlo, mhi, _ = boot(q)
                    g = x["group"] - mkt.reindex(x.index)
                    c = 2 * turn[h, k] * cost(reg, a, k) / 100
                    f = rf.reindex(x.index)
                    y = np.polyfit(x["group"] - f, d, 1)
                    rows.append({"region": reg, "weights": h, "period": f"{a}-{b}", "fifth": k, "months": len(x), "gross": m, "t": tt, "lo": lo, "hi": hi,
                                 "cost": c, "net": m - c, "net_t": (m - c) / se, "net_double": m - 2 * c, "less_market": mm, "less_market_t": mt, "group_less_market": g.mean() * 1200,
                                 "less_market_net": mm - c, "less_market_net_t": (mm - c) / (mm / mt), "tracking": d.std(ddof=1) * 12 ** 0.5 * 100, "beta_extra": y[0], "alpha": y[1] * 1200,
                                 "years_up": (d.groupby(d.index.year).sum() > 0).mean(), "winner_names": n[fifth(k)[-1]].loc[a:b].mean()})
                for k in (1, 2):
                    d = (adv[k] - adv[5]).dropna()
                    m, tt, lo, hi, _ = boot(d)
                    rows.append({"region": reg, "weights": h, "period": f"{a}-{b}", "fifth": f"{k} less 5", "months": len(d), "gross": m, "t": tt, "lo": lo, "hi": hi})
    d = pd.DataFrame(rows)
    d.to_csv(OUT / "p2_published.csv", index=False, float_format="%.3f")
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 400)
    print(d.round(2).to_string(index=False))
    for (reg, h, k), g in d.groupby(["region", "weights", "fifth"], sort=False):
        fig = "; ".join(f"{x.period} {x.gross:+.1f} (t {x.t:.1f})" + ("" if pd.isna(x.net) else f", net {x.net:+.1f}, double {x.net_double:+.1f}, less market {x.less_market:+.1f} (t {x.less_market_t:.1f})") for x in g.itertuples())
        log("P2 published", f"{reg}, {h}, size fifth {k}: winners less own group, points a year", f"{g.period.iloc[0][:4]} to 2021", fig, "check")
    # cross-check: the open-source copy of the same sort (2 x 3, value weighted), small winners against all small
    o = pd.read_parquet(STORE / "ext/osap/clean/ports_ff93style.parquet", filters=[("signalname", "==", "Mom12m"), ("date", "<=", pd.Timestamp(END))])
    r, w = (o.pivot(index="date", columns="port", values=v) for v in ("ret", "Nlong"))
    scale = 1.0 if r["SH"].abs().max() > 3 else 100.0
    parts = []
    for size in ("S", "B"):
        c = [size + z for z in "LMH"]
        x = (r[size + "H"] - (r[c] * w[c]).sum(axis=1) / w[c].sum(axis=1)) * scale / 100
        parts.append(size + ": " + "; ".join(f"{a}-{b} {boot(x.loc[a:b])[0]:+.1f} (t {boot(x.loc[a:b])[1]:.1f})" for a, b in PER["us"]))
    log("P2 published", "ext/osap Mom12m 2 x 3, winners less all of the same half (S small, B large; group weighted by number), gross", "1927 to 2021", " | ".join(parts), "check")


if __name__ == "__main__":
    main()
