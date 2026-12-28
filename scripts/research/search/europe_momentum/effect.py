# ruff: noqa: E501
"""Step 1: the published effect. Form fixed in plan.yaml. Writes effect.csv (statistics only) and trials.csv."""

import numpy as np
import pandas as pd
from common import ALL, HERE, PERIODS, PLAN, boot, ecb, french, jkp, log, sorted_books

CURRENCY = {"gbr": "GBP", "che": "CHF", "swe": "SEK", "nor": "NOK", "dnk": "DKK"}
SMALL_CENTRES = ["bel", "aut", "dnk", "fin", "nor"]
rows = []


def add(idea, variant, x, periods=PERIODS):
    parts = []
    for a, b in periods:
        z = x.loc[a:b].dropna()
        if len(z) < 60:
            continue
        m, t, lo, hi, se = boot(z)
        up = (z.groupby(z.index.year).sum() > 0).mean()
        rows.append({"idea": idea, "variant": variant, "period": f"{a}-{b}", "months": len(z), "points": m, "t": t, "lo": lo,
                     "hi": hi, "error": se, "years_up": up, "tracking": z.std(ddof=1) * 12**0.5 * 100})
        parts.append(f"{a}-{b} {m:+.1f} (t {t:.1f}, {lo:+.1f} to {hi:+.1f})")
    log(idea, variant, "to 2021", "; ".join(parts), "screen")


def month(x):
    return x.set_axis(x.index.to_period("M").to_timestamp("M").normalize())


def main():
    eu = {k: month(v) for k, v in sorted_books("europe_").items()}
    us = {k: month(v) for k, v in sorted_books("").items()}
    usd = month(ecb()["USD"].resample("ME").last()).pct_change()
    for h in ("vw", "ew"):
        for k in range(1, 6):
            d = eu[h, k]["win"] - eu[h, k]["group"]
            add("EM1", f"French Europe {h} fifth {k}, winners less group, dollars", d)
            add("EM1", f"French US {h} fifth {k}, winners less group", (us[h, k]["win"] - us[h, k]["group"]).loc["1990-11":])
            if h == "vw":
                add("EM1", f"French Europe {h} fifth {k}, the same in euro", (d / (1 + usd)).loc["1999-02":], PERIODS[1:])
        add("EM1", f"French Europe {h}, fifth 2 less fifth 5 (gradient)",
            (eu[h, 2]["win"] - eu[h, 2]["group"]) - (eu[h, 5]["win"] - eu[h, 5]["group"]))
    # countries
    ret, n = jkp(("ret", "n_stocks"))
    ret, n = month(ret), month(n)
    ret = ret.loc["1990-11":]
    n = n.reindex(ret.index)
    fx = ecb()
    local = {}
    for c in ALL:
        cur = CURRENCY.get(c)
        q = fx["USD"] / (fx[cur] if cur else 1)      # dollars per unit of the country's currency
        local[c] = ret[c] / (1 + month(q.resample("ME").last()).pct_change())
    share, sp = {}, {}
    for a, b in PERIODS:
        w = sum((eu["vw", k]["win"] - eu["vw", k]["group"]).loc[a:b].mean() for k in (2, 3, 4))
        s = sum((eu["vw", k]["win"] - eu["vw", k]["lose"]).loc[a:b].mean() for k in (2, 3, 4))
        share[a, b] = w / s
    log("EM2", "winners' share of the winners-less-losers spread, French Europe fifths 2 to 4", "to 2021",
        "; ".join(f"{a}-{b} {v:.2f}" for (a, b), v in share.items()), "check")
    sp = {c: ret[c] for c in PLAN["jkp"]["countries"]}
    sp["nordics"] = ret[PLAN["jkp"]["nordics"]].mean(axis=1)
    sp |= {c: ret[c] for c in PLAN["jkp"]["nordics"]}
    w = n.where(ret.notna()).shift(1)
    sp["europe by stocks"] = (ret * w).sum(axis=1) / w.sum(axis=1)
    sp["europe equal"] = ret.mean(axis=1)
    for c, x in sp.items():
        add("EM2", f"JKP {c}, top less bottom third, dollars", x)
        if c in local:
            add("EM2", f"JKP {c}, the same in its own currency", local[c].loc["1999-02":], PERIODS[1:])
    # agreement of the two data sets
    wml = month(french("europe_mom_factor__factors_monthly")["WML"])
    add("EM1", "French Europe momentum factor (half small, half big), long less short", wml)
    for a, b in PERIODS:
        j = pd.concat([sp["europe by stocks"], wml], axis=1).loc[a:b].dropna()
        m, t, lo, hi, _ = boot(j.iloc[:, 0] - j.iloc[:, 1])
        log("EM3", "JKP Europe less French WML", f"{a}-{b}", f"correlation {j.corr().iloc[0, 1]:.2f}, difference {m:+.1f} points (t {t:.1f}, {lo:+.1f} to {hi:+.1f})")
    # small against large financial centres; fall between the two halves
    small = ret[SMALL_CENTRES].mean(axis=1)
    large = ret[[c for c in ALL if c not in SMALL_CENTRES]].mean(axis=1)
    add("EM4", "JKP small financial centres less large ones", small - large)
    for tag, b in (("Europe", eu), ("US", us)):
        for k in (2, 3, 5):
            d = (b["vw", k]["win"] - b["vw", k]["group"]).loc["1990-11":]
            x, y = boot(d.loc[:"2009"]), boot(d.loc["2010":])
            z = (y[0] - x[0]) / np.hypot(x[4], y[4])
            log("EM4", f"{tag} fifth {k}: 1990-2009 against 2010-2021", "to 2021", f"{x[0]:+.1f} to {y[0]:+.1f}, change {y[0] - x[0]:+.1f} (t {z:.1f})")
    d = pd.DataFrame(rows)
    d.to_csv(HERE / "effect.csv", index=False, float_format="%.3f")
    pd.set_option("display.width", 250, "display.max_rows", 600, "display.max_colwidth", 80)
    v = d.assign(f=[f"{p:+.1f} ({t:.1f})" for p, t in zip(d["points"], d["t"], strict=True)])
    print(v.pivot_table(index="variant", columns="period", values="f", aggfunc="first", sort=False).to_string())
    print(share)
    e = d[(d["period"] == "2010-2021") & d["variant"].str.startswith("JKP")]
    print("estimated long side 2010-21", {r.variant[4:]: round(r.points * share["2010", "2021"], 1) for r in e.itertuples() if "dollars" in r.variant})


if __name__ == "__main__":
    main()
